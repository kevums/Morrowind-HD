#include "platform/ps3/renderer/ViewerTraversalStats.hpp"

#include <cstdlib>
#include <iostream>
#include <limits>
#include <stdexcept>

using OpenMWPS3::Renderer::ViewerTraversalStats;
namespace
{
    void check(bool ok, const char* message)
    {
        if (!ok) { std::cerr << message << '\n'; std::exit(1); }
    }
    struct Viewer
    {
        enum Model { SingleThreaded, Threaded };
        Model model = SingleThreaded;
        std::vector<osg::Camera*> cameras;
        Model getThreadingModel() const { return model; }
        void getCameras(std::vector<osg::Camera*>& out) { out = cameras; }
    };
    osg::ref_ptr<osg::Camera> makeCamera(bool collecting = false)
    {
        osg::ref_ptr<osg::Camera> camera = new osg::Camera;
        camera->setStats(new osg::Stats("host camera", 2));
        camera->getStats()->collectStats("rendering", collecting);
        return camera;
    }
    void publish(osg::Stats& stats, unsigned frame, double base = 1)
    {
        stats.setAttribute(frame, "Cull traversal begin time", base);
        stats.setAttribute(frame, "Cull traversal end time", base + .02);
        stats.setAttribute(frame, "Cull traversal time taken", .02);
        stats.setAttribute(frame, "Draw traversal begin time", base + .021);
        stats.setAttribute(frame, "Draw traversal end time", base + .121);
        stats.setAttribute(frame, "Draw traversal time taken", .1);
    }
}

int main()
{
    auto a = makeCamera(), b = makeCamera(true);
    Viewer viewer { Viewer::SingleThreaded, { a, b } };
    {
        ViewerTraversalStats sample;
        sample.begin(viewer, 40, true);
        check(a->getStats()->collectStats("rendering") && b->getStats()->collectStats("rendering"), "collection enabled");
        publish(*a->getStats(), 40); publish(*b->getStats(), 40, 1.2);
        sample.finish(40);
        check(sample.valid() && sample.cameraCount() == 2 && sample.camera(1).seconds[2] == .02, "current frame and both cameras retained");
        double cull = 0, draw = 0;
        check(sample.traversalTotals(cull, draw) && std::abs(cull - .04) < 1e-9 && std::abs(draw - .2) < 1e-9,
            "nonoverlapping camera intervals produce wall-time totals");
        check(!a->getStats()->collectStats("rendering") && b->getStats()->collectStats("rendering"), "original collection values restored");
    }
    {
        ViewerTraversalStats sample;
        sample.begin(viewer, 42, true);
        publish(*a->getStats(), 42); publish(*b->getStats(), 42, 1.1);
        sample.finish(42);
        double cull = 0, draw = 0;
        check(sample.valid() && !sample.traversalTotals(cull, draw), "overlapping camera intervals cannot produce wall-time totals");
    }
    try
    {
        ViewerTraversalStats sample; sample.begin(viewer, 41, true);
        throw std::runtime_error("simulated render exception");
    }
    catch (const std::runtime_error&) {}
    check(!a->getStats()->collectStats("rendering") && b->getStats()->collectStats("rendering"), "exception restores collection");
    for (unsigned scenario = 0; scenario < 9; ++scenario)
    {
        auto camera = makeCamera(); Viewer current { Viewer::SingleThreaded, { camera } };
        if (scenario == 0) current.cameras.clear();
        if (scenario == 1) current.cameras.resize(9, camera);
        if (scenario == 2) current.model = Viewer::Threaded;
        if (scenario == 3) camera->setStats(nullptr);
        if (scenario == 4) current.cameras.push_back(camera);
        ViewerTraversalStats sample; sample.begin(current, 80, true);
        if (camera->getStats()) publish(*camera->getStats(), scenario == 5 ? 79 : 80);
        if (scenario == 6) camera->getStats()->setAttribute(80, "Draw traversal time taken", std::numeric_limits<double>::quiet_NaN());
        if (scenario == 7) camera->getStats()->setAttribute(80, "Cull traversal time taken", .5);
        sample.finish(scenario == 8 ? 81 : 80);
        check(!sample.valid(), "invalid/missing/stale/overlapping camera evidence must not be accepted");
        if (camera->getStats()) check(!camera->getStats()->collectStats("rendering"), "failure restores flags");
    }
    {
        ViewerTraversalStats sample; sample.begin(viewer, 100, false); sample.finish(100);
        check(!sample.valid() && !a->getStats()->collectStats("rendering"), "disabled observer is inert");
    }
    {
        auto camera = makeCamera(); Viewer current { Viewer::SingleThreaded, { camera } };
        ViewerTraversalStats sample; sample.begin(current, 100, true);
        auto oldStats = osg::ref_ptr<osg::Stats>(camera->getStats());
        publish(*oldStats, 100); camera->setStats(new osg::Stats("replacement"));
        sample.finish(100);
        check(!sample.valid() && !oldStats->collectStats("rendering"), "replacement invalidates evidence and restores original stats");
    }
    std::cout << "WP1351_VIEWER_STATS_HOST_PASS live_osg=1 cameras=2 restoration=1 exception=1 stale=1 invalid=9 disabled=1 replacement=1\n";
}
