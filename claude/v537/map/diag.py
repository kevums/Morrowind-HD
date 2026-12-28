"""DIAGNOSTIC, never for a package: the shipped renderer (bridge535a) that lists every draw of each small-map picture.

One line per draw: program, accepted or refused and why, vertices, depth state, position in front of the map camera
and the depth that position gets. The lines are printed at the end of a picture, so they do not slow its drawing.
  python3 -B claude/v537/map/build_diag.py splitscreen-backend-537-mapdiag-a      (WSL)
"""
TOP = '''
// DIAGNOSTIC (claude/v537/map/diag.py): the draws of one small-map picture.
#include <string>
namespace
{
    struct ClaudeMapDiag
    {
        std::string text;
        unsigned capture = 0, draws = 0, refused = 0;
        std::array<float, 16> projection {};
    } claudeMapDiag;
}
'''
IN_SUBMIT = '''        static bool claudeMapInside = false;
        if (mLocalMapSurfaceActive && !claudeMapInside)
        {
            claudeMapInside = true;
            const bool ok = submit(packet);
            claudeMapInside = false;
            auto& diag = claudeMapDiag;
            if (diag.draws == 0)
                diag.projection = packet.projection;
            ++diag.draws;
            diag.refused += ok ? 0U : 1U;
            if (diag.text.size() < 200000U)
            {
                const float z = packet.modelView[11];
                const float depth = (packet.projection[10] * z + packet.projection[11]) * .5f + .5f;
                char line[256];
                std::snprintf(line, sizeof(line),
                    "MAPDRAW %u %u p=%u ok=%u why=%u n=%u z=%u%u f=%u cull=%u blend=%u at=%u cm=%u lights=%u "
                    "at=%.0f,%.0f,%.0f depth=%.4f near=%.2f far=%.2f vp=%u,%u,%u,%u g=%llx t=%llx\\n",
                    diag.capture, diag.draws, unsigned(packet.program), unsigned(ok), unsigned(mLastRejectReason),
                    packet.count, unsigned(packet.depthTest), unsigned(packet.depthWrite), unsigned(packet.depthCompare),
                    unsigned(packet.cullMode), unsigned(packet.blendMode), unsigned(packet.alphaTest),
                    unsigned(packet.colorWriteMask), unsigned(packet.lightCount), double(packet.modelView[3]),
                    double(packet.modelView[7]), double(z), double(depth), double(packet.depthNear), double(packet.depthFar),
                    unsigned(packet.viewport.x), unsigned(packet.viewport.y), unsigned(packet.viewport.width),
                    unsigned(packet.viewport.height), static_cast<unsigned long long>(packet.geometry),
                    static_cast<unsigned long long>(packet.texture));
                diag.text += line;
            }
            return ok;
        }
'''
AT_BEGIN = '''        ++claudeMapDiag.capture;
        claudeMapDiag.draws = claudeMapDiag.refused = 0;
        claudeMapDiag.text.clear();
'''
AT_END = '''        {
            auto& diag = claudeMapDiag;
            const auto& p = diag.projection;
            std::printf("MAPSHOT %u draws=%u refused=%u p=%.6f,%.6f,%.6f,%.6f z=%.8f,%.6f\\n", diag.capture, diag.draws,
                diag.refused, double(p[0]), double(p[3]), double(p[5]), double(p[7]), double(p[10]), double(p[11]));
            for (std::size_t at = 0; at < diag.text.size(); at += 1024)
                std::fwrite(diag.text.data() + at, 1, std::min<std::size_t>(1024, diag.text.size() - at), stdout);
            std::printf("MAPSHOT_END %u\\n", diag.capture);
            std::fflush(stdout);
            diag.text.clear();
        }
'''


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def transform(code):
    code = once(code, '#include <sys/memory.h>\n', '#include <sys/memory.h>\n' + TOP)
    head = '    bool RsxNativeWorldBackend::submit(const Renderer::NativeDrawPacket& packet)\n    {\n'
    code = once(code, head, head + IN_SUBMIT)
    code = once(code, '        mLocalMapSurfaceActive = true;\n', '        mLocalMapSurfaceActive = true;\n' + AT_BEGIN)
    return once(code, '        if (!mLocalMapSurfaceActive) return;\n', '        if (!mLocalMapSurfaceActive) return;\n' + AT_END)
