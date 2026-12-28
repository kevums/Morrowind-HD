// Host-only metadata inspection. Do not export owner geometry or textures.
#include <NifFile.hpp>
#include <Particles.hpp>
#include <cmath>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace
{
    void string(std::ostream& out, std::string_view value)
    {
        out << '"';
        for (unsigned char ch : value)
        {
            if (ch == '"' || ch == '\\') out << '\\' << ch;
            else if (ch < 32 || ch >= 127)
                out << "\\u00" << std::hex << std::setw(2) << std::setfill('0')
                    << static_cast<unsigned int>(ch) << std::dec;
            else out << ch;
        }
        out << '"';
    }

    void inspect(const std::filesystem::path& path, std::ostream& out)
    {
        nifly::NifFile nif;
        const int status = nif.Load(path);
        if (status != 0) throw std::runtime_error("nifly Load failed: " + std::to_string(status));
        auto& header = nif.GetHeader();
        if (!header.GetVersion().IsMW()) throw std::runtime_error("Expected a Morrowind-family NIF");
        out << "{\"schema\":1,\"source_name\":";
        string(out, path.filename().string());
        out << ",\"version\":";
        string(out, header.GetVersion().GetVersionInfo());
        out << ",\"block_count\":" << header.GetNumBlocks() << ",\"blocks\":[";
        for (unsigned int id = 0; id < header.GetNumBlocks(); ++id)
        {
            auto* block = header.GetBlock<nifly::NiObject>(id);
            if (!block) throw std::runtime_error("Null block in loaded NIF");
            if (id) out << ',';
            out << "{\"id\":" << id << ",\"type\":";
            string(out, block->GetBlockName());
            if (auto* object = dynamic_cast<nifly::NiObjectNET*>(block))
            {
                out << ",\"name\":"; string(out, object->name.get());
                out << ",\"controller\":" << object->controllerRef.index;
                out << ",\"extra_data\":" << object->extraDataRef.index;
            }
            if (auto* node = dynamic_cast<nifly::NiAVObject*>(block))
            {
                out << ",\"flags\":" << node->flags << ",\"parent\":"
                    << nif.GetBlockID(nif.GetParentNode(node)) << ",\"properties\":[";
                bool first = true;
                for (const auto& property : node->propertyRefs)
                {
                    if (!first) out << ',';
                    first = false;
                    out << property.index;
                }
                out << ']';
            }
            if (auto* shape = dynamic_cast<nifly::NiShape*>(block))
            {
                std::vector<nifly::Vector3> vertices;
                std::vector<nifly::Vector2> uvs;
                std::vector<nifly::Color4> colors;
                std::vector<nifly::Triangle> triangles;
                nif.GetVertsForShape(shape, vertices);
                nif.GetUvsForShape(shape, uvs);
                nif.GetColorsForShape(shape, colors);
                shape->GetTriangles(triangles);
                for (const auto& triangle : triangles)
                    if (triangle.p1 >= vertices.size() || triangle.p2 >= vertices.size()
                        || triangle.p3 >= vertices.size()) throw std::runtime_error("Invalid triangle index");
                const auto* normals = nif.GetNormalsForShape(shape);
                out << ",\"vertices\":" << vertices.size() << ",\"normals\":"
                    << (normals ? normals->size() : 0) << ",\"uvs\":" << uvs.size()
                    << ",\"colors\":" << colors.size() << ",\"triangles\":" << triangles.size();
            }
            if (auto* material = dynamic_cast<nifly::NiMaterialProperty*>(block))
            {
                if (!std::isfinite(material->GetAlpha())) throw std::runtime_error("Nonfinite material alpha");
                out << ",\"material_alpha\":" << std::setprecision(std::numeric_limits<float>::max_digits10)
                    << material->GetAlpha();
            }
            if (auto* alpha = dynamic_cast<nifly::NiAlphaProperty*>(block))
                out << ",\"alpha_flags\":" << alpha->flags << ",\"alpha_threshold\":"
                    << static_cast<unsigned int>(alpha->threshold);
            if (auto* depth = dynamic_cast<nifly::NiZBufferProperty*>(block))
                out << ",\"depth_flags\":" << depth->flags << ",\"depth_test_function\":" << depth->testFunction;
            if (auto* texture = dynamic_cast<nifly::NiTexturingProperty*>(block))
                out << ",\"texture_flags\":" << texture->flags << ",\"texture_apply_mode\":"
                    << texture->applyMode << ",\"has_base_texture\":" << (texture->hasBaseTex ? "true" : "false");
            if (auto* controller = dynamic_cast<nifly::NiTimeController*>(block))
                out << ",\"controller_flags\":" << controller->flags << ",\"next_controller\":"
                    << controller->nextControllerRef.index << ",\"target\":" << controller->targetRef.index;
            if (auto* extra = dynamic_cast<nifly::NiExtraData*>(block))
                out << ",\"next_extra_data\":" << extra->nextExtraDataRef.index;
            if (auto* extra = dynamic_cast<nifly::NiStringExtraData*>(block))
            {
                out << ",\"string_data\":";
                string(out, extra->stringData.get());
            }
            if (auto* particle = dynamic_cast<nifly::NiParticleSystemController*>(block))
                out << ",\"emitter\":" << particle->emitterRef.index;
            out << '}';
        }
        out << "]}\n";
    }
}

int main(int argc, char** argv)
{
    if (argc != 2)
    {
        std::cerr << "usage: openmw_ps3_nif_render_state_inspector INPUT.nif\n";
        return 2;
    }
    try
    {
        // Avoid partial JSON on decoder/validation failure.
        std::ostringstream output;
        inspect(argv[1], output);
        std::cout << output.str();
        return std::cout ? 0 : 1;
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
