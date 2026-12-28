#include <platform/ps3/diagnostics/StartupScriptTrace.hpp>
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>

using Trace = OpenMWPS3::Diagnostic::StartupScriptTrace;
static unsigned samples = 0;
static std::int64_t clockSample() { ++samples; errno = ERANGE; return samples * 1000; }
static std::string read(const std::string& path)
{
    std::ifstream in(path);
    return { std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>() };
}
static unsigned lines(const std::string& text)
{
    unsigned n = 0; for (char c : text) n += c == '\n'; return n;
}
int main(int argc, char** argv)
{
    assert(argc == 2);
    const std::filesystem::path root(argv[1]); std::filesystem::create_directory(root);
    const auto path = (root / "normal.txt").string();
    Trace trace(path.c_str(), clockSample);
    errno = EDOM;
    { Trace::Span disabled(trace, "run", "none"); disabled.complete(); }
    assert(!trace.active() && samples == 0 && errno == EDOM);
    {
        Trace::Session session(trace);
        { Trace::Session nested(trace); nested.complete(); }
        for (unsigned pass = 1; pass <= 5; ++pass)
        {
            trace.setPass(pass);
            Trace::Span outer(trace, "pass", "none");
            Trace::Span run(trace, "run", "a=b script\n");
            if (pass == 1) { Trace::Span compile(trace, "compile", "test"); compile.complete(); }
            Trace::Span target(trace, "target", "test"); target.finish(); target.finish();
            { Trace::Span execute(trace, "execute", "test"); execute.complete(); }
            run.complete(); outer.complete();
        }
        session.complete();
    }
    assert(errno == EDOM && !trace.active());
    const auto normal = read(path);
    assert(lines(normal) == 44 && normal.find("script=a_b_script_") != std::string::npos);
    assert(normal.find("event=exit phase=startup span=0 parent=0 script=none result=1 lost=0 dropped=0") != std::string::npos);
    const auto count = samples;
    { Trace::Session later(trace); Trace::Span run(trace, "run", "later"); later.complete(); }
    assert(samples == count && read(path) == normal);

    const auto failure = (root / "failure.txt").string();
    Trace failed(failure.c_str(), clockSample);
    try
    {
        Trace::Session session(failed);
        Trace::Span run(failed, "run", "failure");
        try { Trace::Span execute(failed, "execute", "failure"); throw 1; } catch (int) {}
        { Trace::Span compile(failed, "compile", std::string(200, 'x').c_str()); compile.complete(false); }
        run.complete(false);
        throw 2;
    }
    catch (int) {}
    const auto f = read(failure);
    assert(lines(f) == 8 && !failed.active());
    assert(f.find("phase=execute span=2 parent=1 script=failure result=-1") != std::string::npos);
    assert(f.find("phase=compile span=3 parent=1 script=" + std::string(64, 'x') + " result=0") != std::string::npos);
    assert(f.find("phase=startup span=0 parent=0 script=none result=-1") != std::string::npos);

    const auto retry = (root / "missing" / "retry.txt").string();
    Trace recovery(retry.c_str(), clockSample);
    {
        Trace::Session session(recovery);
        std::filesystem::create_directory(root / "missing");
        { std::ofstream stale(retry); stale << "stale\n"; }
        errno = EDOM;
        { Trace::Span run(recovery, "run", "recovery"); run.complete(); }
        session.complete();
    }
    assert(errno == EDOM);
    assert(read(retry).find("stale") == std::string::npos && read(retry).find("lost=1") != std::string::npos);

    const auto cap = (root / "bounded.txt").string();
    Trace bounded(cap.c_str(), clockSample);
    {
        Trace::Session session(bounded);
        for (unsigned n = 0; n < 10000; ++n) { Trace::Span s(bounded, "run", "bounded"); s.complete(); }
        session.complete();
    }
    const auto b = read(cap);
    assert(lines(b) == Trace::RecordLimit + 1);
    assert(b.find("phase=startup span=0 parent=0 script=none result=1 lost=0 dropped=17953") != std::string::npos);
    assert(b.size() < 384 * (Trace::RecordLimit + 1));
    std::puts("WP1412_STARTUP_HOST_PASS inactive=1 passes=5 nested=1 explicit_finish=1 success_false_unwind=1 errno=1 recovery=1 bounds=1 terminal_reserved=1");
}
