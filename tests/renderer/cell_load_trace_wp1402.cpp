#include <platform/ps3/world/CellLoadTrace.hpp>
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>

using Trace = OpenMWPS3::Diagnostic::CellLoadTrace;
static unsigned int samples = 0;
static Trace::Memory sample()
{
    ++samples;
    errno = ERANGE;
    return { samples * 1000, 0, 123456, 100, 60, 40 };
}
static std::string read(const std::filesystem::path& path)
{
    std::ifstream stream(path);
    return { std::istreambuf_iterator<char>(stream), std::istreambuf_iterator<char>() };
}
static std::size_t lines(const std::string& text)
{
    std::size_t result = 0;
    for (char ch : text) result += ch == '\n';
    return result;
}
int main(int argc, char** argv)
{
    assert(argc == 2);
    const std::filesystem::path dir(argv[1]);
    std::filesystem::create_directory(dir);
    const auto normal = (dir / "normal.txt").string();
    Trace trace(normal.c_str(), sample);
    errno = EDOM;
    trace.record("inactive");
    assert(samples == 0 && errno == EDOM && !std::filesystem::exists(normal));
    errno = EDOM;
    {
        Trace::Scope scope(trace);
        assert(trace.active() && errno == EDOM);
        {
            Trace::Scope nested(trace);
            trace.object("begin", "rendering", 1, "object with=spaces\n");
        }
        assert(trace.active());
        trace.object("object_return", "rendering", 1, std::string(300, 'x').c_str());
        trace.object("progress_return", "rendering", 1, "id");
        trace.record("interior_body_complete");
    }
    const auto before = read(normal);
    assert(!trace.active() && lines(before) == 6 && errno == EDOM);
    assert(before.find("object=object_with_spaces_") != std::string::npos);
    assert(before.find("object=" + std::string(64, 'x') + " sampled_us=") != std::string::npos);
    assert(before.find("stage=interior_scope_exit") != std::string::npos);
    const auto count = samples;
    { Trace::Scope later(trace); trace.record("should_not_write"); }
    assert(samples == count && read(normal) == before);

    const auto unwound = (dir / "unwound.txt").string();
    Trace exceptionTrace(unwound.c_str(), sample);
    try { Trace::Scope scope(exceptionTrace); throw 1; } catch (int) {}
    assert(!exceptionTrace.active() && lines(read(unwound)) == 2);
    assert(read(unwound).find("interior_body_complete") == std::string::npos);

    const auto recovery = (dir / "missing" / "recovered.txt").string();
    Trace recovered(recovery.c_str(), sample);
    errno = EDOM;
    assert(recovered.begin() && errno == EDOM);
    std::filesystem::create_directory(dir / "missing");
    { std::ofstream old(recovery); old << "stale previous run\n"; }
    errno = EDOM;
    recovered.record("recovered");
    recovered.end();
    assert(read(recovery).find("stale") == std::string::npos);
    assert(read(recovery).find("sequence=2 stage=recovered") != std::string::npos);
    assert(read(recovery).find("lost=1") != std::string::npos);
    assert(errno == EDOM);

    const auto bound = (dir / "bounded.txt").string();
    Trace bounded(bound.c_str(), sample);
    bounded.begin();
    for (unsigned int i = 0; i < 10000; ++i) bounded.record("sample");
    bounded.end();
    assert(lines(read(bound)) == Trace::RecordLimit);
    assert(read(bound).find("sequence=2048 stage=record_limit") != std::string::npos);
    assert(std::filesystem::file_size(bound) < 512 * Trace::RecordLimit);

    const auto objects = (dir / "objects.txt").string();
    Trace objectTrace(objects.c_str(), sample);
    objectTrace.begin();
    for (const char* pass : { "rendering", "physics" })
        for (unsigned int i = 1; i <= 1000; ++i)
            for (const char* stage : { "begin", "object_return", "progress_return" })
                objectTrace.object(stage, pass, i, "test_object");
    objectTrace.record("after_both_passes");
    objectTrace.end();
    assert(lines(read(objects)) == 3 + 2 * (3 * Trace::ObjectLimit + 1));
    assert(read(objects).find("stage=after_both_passes") != std::string::npos);
    assert(read(objects).find("stage=record_limit") == std::string::npos);
    std::puts("WP1402_CELL_TRACE_HOST_PASS inactive=1 scope=1 nesting=1 unwind=1 recovery=1 errno=1 bounds=1 object_cap=1");
}
