#include "OsgContract.hpp"
#include "OsgFrontendGlShim.hpp"

#include <OpenThreads/Atomic>
#include <OpenThreads/Barrier>
#include <OpenThreads/Condition>
#include <OpenThreads/Mutex>
#include <OpenThreads/Thread>

#include <osg/ComputeBoundsVisitor>
#include <osg/CullStack>
#include <osg/Drawable>
#include <osg/Geode>
#include <osg/Group>
#include <osg/MatrixTransform>
#include <osg/StateSet>
#include <osg/Version>
#include <osgUtil/RenderBin>
#include <osgUtil/RenderLeaf>
#include <osgUtil/StateGraph>

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <set>
#include <string>
#include <vector>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);
    constexpr std::uint32_t sThreadCount = 3;

    void writeStage(const char* stage)
    {
#ifdef __PSL1GHT__
        std::FILE* file
            = std::fopen("/dev_hdd0/tmp/openmw_ps3_wp420_osg.txt", "ab");
        if (file == nullptr)
            return;
        std::fprintf(file, "osg_stage %s\n", stage);
        std::fclose(file);
#else
        (void)stage;
#endif
    }

    [[maybe_unused]] int writeStartupResult(unsigned int level, bool passed)
    {
#ifdef __PSL1GHT__
        std::FILE* file
            = std::fopen("/dev_hdd0/tmp/openmw_ps3_wp420_osg.txt", "wb");
        if (file != nullptr)
        {
            std::fprintf(file, "osg_startup level=%u passed=%u\n", level,
                passed ? 1U : 0U);
            std::fprintf(file,
                "OPENMW_PS3_WP420_OSG_STARTUP_END failures=%u\n",
                passed ? 0U : 1U);
            std::fclose(file);
        }
#endif
        std::printf("osg_startup level=%u passed=%u\n", level,
            passed ? 1U : 0U);
        std::printf("OPENMW_PS3_WP420_OSG_STARTUP_END failures=%u\n",
            passed ? 0U : 1U);
        return passed ? 0 : 1;
    }

    [[maybe_unused]] void hashU32(
        std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    [[maybe_unused]] void hashI64(
        std::uint64_t& hash, std::int64_t value)
    {
        const auto bits = static_cast<std::uint64_t>(value);
        for (unsigned int byte = 0; byte < 8; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(bits >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    std::int64_t quantize(double value)
    {
        const double scaled = value * 1000.0;
        return static_cast<std::int64_t>(
            scaled >= 0.0 ? scaled + 0.5 : scaled - 0.5);
    }

    struct ThreadShared
    {
        OpenThreads::Mutex mutex;
        OpenThreads::Condition condition;
        OpenThreads::Barrier barrier{ static_cast<int>(sThreadCount + 1) };
        OpenThreads::Atomic atomicCounter;
        std::uint32_t mutexCounter = 0;
        std::uint32_t waiting = 0;
        std::uint32_t release = 0;
        std::uint32_t conditionWaitPassed = 0;
    };

    class ContractThread final : public OpenThreads::Thread
    {
    public:
        ContractThread(ThreadShared& shared, std::uint32_t index)
            : mShared(shared)
            , mIndex(index)
        {
        }

        void run() override
        {
            currentThreadPassed = CurrentThread() == this ? 1U : 0U;
            currentThreadId = CurrentThreadId();
            threadId = getThreadId();
            processId = getProcessId();

            mShared.barrier.block();
            barrierPassed = 1;

            if (mShared.mutex.lock() != 0)
            {
                ++apiErrors;
                return;
            }
            ++mShared.mutexCounter;
            if (mIndex == 0)
            {
                mShared.waiting = 1;
                int waitResult = 0;
                while (mShared.release == 0 && waitResult == 0)
                    waitResult = mShared.condition.wait(&mShared.mutex);
                if (waitResult == 0 && mShared.release != 0)
                    mShared.conditionWaitPassed = 1;
                else
                    ++apiErrors;
            }
            if (mShared.mutex.unlock() != 0)
                ++apiErrors;
            ++mShared.atomicCounter;
        }

        std::uint32_t currentThreadPassed = 0;
        std::uint32_t barrierPassed = 0;
        std::uint32_t apiErrors = 0;
        std::size_t currentThreadId = 0;
        std::size_t threadId = 0;
        std::size_t processId = 0;

    private:
        ThreadShared& mShared;
        std::uint32_t mIndex = 0;
    };

    struct SceneResult
    {
        std::uint32_t sceneGraphPassed = 0;
        std::uint32_t boundsPassed = 0;
        std::uint32_t cullingPassed = 0;
        std::uint32_t renderOrderPassed = 0;
        std::uint32_t visibleBounds = 0;
        std::uint32_t culledBounds = 0;
        std::uint32_t orderedLeaves = 0;
        std::array<std::int64_t, 6> boundsQ3 {};
    };

    void collectLeaf(const osgUtil::RenderLeaf* leaf,
        std::vector<unsigned int>& order, std::vector<std::string>& names)
    {
        if (leaf == nullptr || leaf->getDrawable() == nullptr)
            return;
        order.push_back(leaf->_traversalOrderNumber);
        names.emplace_back(leaf->getDrawable()->getName());
    }

    void collectRenderOrder(const osgUtil::RenderBin& bin,
        std::vector<unsigned int>& order, std::vector<std::string>& names)
    {
        auto child = bin.getRenderBinList().begin();
        for (; child != bin.getRenderBinList().end() && child->first < 0; ++child)
            collectRenderOrder(*child->second, order, names);
        for (const osgUtil::RenderLeaf* leaf : bin.getRenderLeafList())
            collectLeaf(leaf, order, names);
        for (const osgUtil::StateGraph* graph : bin.getStateGraphList())
        {
            if (graph == nullptr)
                continue;
            for (const osg::ref_ptr<osgUtil::RenderLeaf>& leaf : graph->_leaves)
                collectLeaf(leaf.get(), order, names);
        }
        for (; child != bin.getRenderBinList().end(); ++child)
            collectRenderOrder(*child->second, order, names);
    }

    osg::ref_ptr<osg::Drawable> makeDrawable(
        const char* name, const osg::BoundingBox& bounds)
    {
        osg::ref_ptr<osg::Drawable> drawable = new osg::Drawable;
        drawable->setName(name);
        drawable->setInitialBound(bounds);
        drawable->setDataVariance(osg::Object::STATIC);
        return drawable;
    }

    [[maybe_unused]] SceneResult runSceneContract()
    {
        SceneResult result;

        osg::ref_ptr<osg::Drawable> sceneDrawable = makeDrawable(
            "scene", osg::BoundingBox(-1.f, -2.f, -1.f, 1.f, 2.f, 1.f));
        osg::ref_ptr<osg::Geode> geode = new osg::Geode;
        geode->setName("geode");
        geode->addDrawable(sceneDrawable);
        osg::ref_ptr<osg::MatrixTransform> transform = new osg::MatrixTransform;
        transform->setName("transform");
        transform->setMatrix(osg::Matrixd::translate(2.0, 3.0, -5.0));
        transform->addChild(geode);
        osg::ref_ptr<osg::Group> root = new osg::Group;
        root->setName("root");
        root->addChild(transform);

        result.sceneGraphPassed = root->getNumChildren() == 1
                && transform->getNumChildren() == 1
                && geode->getNumDrawables() == 1
                && geode->getDrawable(0) == sceneDrawable
            ? 1U
            : 0U;

        osg::ComputeBoundsVisitor boundsVisitor;
        root->accept(boundsVisitor);
        const osg::BoundingBox& bounds = boundsVisitor.getBoundingBox();
        result.boundsQ3 = { quantize(bounds.xMin()), quantize(bounds.yMin()),
            quantize(bounds.zMin()), quantize(bounds.xMax()),
            quantize(bounds.yMax()), quantize(bounds.zMax()) };
        result.boundsPassed = result.boundsQ3
                == std::array<std::int64_t, 6>{ 1000, 1000, -6000,
                    3000, 5000, -4000 }
            ? 1U
            : 0U;

        osg::CullStack cullStack;
        osg::ref_ptr<osg::Viewport> viewport
            = new osg::Viewport(0.0, 0.0, 1280.0, 720.0);
        cullStack.pushViewport(viewport);
        cullStack.pushProjectionMatrix(new osg::RefMatrix(
            osg::Matrixd::ortho(-10.0, 10.0, -10.0, 10.0, 1.0, 100.0)));
        cullStack.pushModelViewMatrix(new osg::RefMatrix(osg::Matrixd::identity()),
            osg::Transform::ABSOLUTE_RF);
        const osg::BoundingBox visible(-1.f, -1.f, -6.f, 1.f, 1.f, -4.f);
        const osg::BoundingBox outside(50.f, 50.f, -6.f, 52.f, 52.f, -4.f);
        result.visibleBounds = cullStack.isCulled(visible) ? 0U : 1U;
        result.culledBounds = cullStack.isCulled(outside) ? 1U : 0U;
        result.cullingPassed
            = result.visibleBounds == 1 && result.culledBounds == 1 ? 1U : 0U;
        cullStack.popModelViewMatrix();
        cullStack.popProjectionMatrix();
        cullStack.popViewport();

        osg::ref_ptr<osg::StateSet> commonState = new osg::StateSet;
        commonState->setMode(GL_DEPTH_TEST, osg::StateAttribute::ON);
        osg::ref_ptr<osg::StateSet> leafState = new osg::StateSet;
        leafState->setMode(GL_BLEND, osg::StateAttribute::OFF);
        osg::ref_ptr<osgUtil::StateGraph> graphRoot = new osgUtil::StateGraph;
        osgUtil::StateGraph* commonGraph = graphRoot->find_or_insert(commonState);
        osgUtil::StateGraph* leafGraph = commonGraph->find_or_insert(leafState);

        osg::ref_ptr<osg::Drawable> negativeDrawable = makeDrawable(
            "negative", osg::BoundingBox(-1.f, -1.f, -1.f, 1.f, 1.f, 1.f));
        osg::ref_ptr<osg::Drawable> stateGraphDrawable = makeDrawable(
            "state-graph", osg::BoundingBox(-1.f, -1.f, -1.f, 1.f, 1.f, 1.f));
        osg::ref_ptr<osg::Drawable> positiveDrawable = makeDrawable(
            "positive", osg::BoundingBox(-1.f, -1.f, -1.f, 1.f, 1.f, 1.f));
        osg::ref_ptr<osg::RefMatrix> projection
            = new osg::RefMatrix(osg::Matrixd::identity());
        osg::ref_ptr<osg::RefMatrix> modelView
            = new osg::RefMatrix(osg::Matrixd::identity());
        osg::ref_ptr<osgUtil::RenderLeaf> negativeLeaf = new osgUtil::RenderLeaf(
            negativeDrawable, projection, modelView, 1.f, 11);
        osg::ref_ptr<osgUtil::RenderLeaf> stateGraphLeaf = new osgUtil::RenderLeaf(
            stateGraphDrawable, projection, modelView, 2.f, 22);
        osg::ref_ptr<osgUtil::RenderLeaf> positiveLeaf = new osgUtil::RenderLeaf(
            positiveDrawable, projection, modelView, 3.f, 33);
        leafGraph->addLeaf(stateGraphLeaf);

        osg::ref_ptr<osgUtil::RenderBin> renderRoot = new osgUtil::RenderBin;
        osgUtil::RenderBin* negativeBin
            = renderRoot->find_or_insert(-2, "RenderBin");
        osgUtil::RenderBin* positiveBin
            = renderRoot->find_or_insert(3, "RenderBin");
        negativeBin->getRenderLeafList().push_back(negativeLeaf.get());
        renderRoot->addStateGraph(leafGraph);
        positiveBin->getRenderLeafList().push_back(positiveLeaf.get());

        std::vector<unsigned int> order;
        std::vector<std::string> names;
        collectRenderOrder(*renderRoot, order, names);
        result.orderedLeaves = static_cast<std::uint32_t>(order.size());
        result.renderOrderPassed = order == std::vector<unsigned int>({ 11, 22, 33 })
                && names == std::vector<std::string>(
                    { "negative", "state-graph", "positive" })
                && graphRoot->find_or_insert(commonState) == commonGraph
                && commonGraph->find_or_insert(leafState) == leafGraph
            ? 1U
            : 0U;
        return result;
    }

    [[maybe_unused]] void writeResult(
        const OpenMWPS3OsgContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file
            = std::fopen("/dev_hdd0/tmp/openmw_ps3_wp420_osg.txt", "wb");
        if (file == nullptr)
            return;
        std::fprintf(file,
            "osg_result passed=%u version=%u scene=%u bounds=%u culling=%u "
            "order=%u frontend_only=%u thread_start=%u condition=%u "
            "barrier=%u atomic=%u started=%u joined=%u unique_ids=%u "
            "visible=%u culled=%u leaves=%u gl_calls=%u api_errors=%u "
            "hash=%016llx\n",
            result.passed, result.versionPassed, result.sceneGraphPassed,
            result.boundsPassed, result.cullingPassed,
            result.renderOrderPassed, result.frontendOnlyPassed,
            result.threadStartPassed, result.mutexConditionPassed,
            result.barrierPassed, result.atomicPassed, result.threadsStarted,
            result.threadsJoined, result.uniqueThreadIds,
            result.visibleBounds, result.culledBounds, result.orderedLeaves,
            result.glCalls, result.apiErrors,
            static_cast<unsigned long long>(result.semanticHash));
        std::fprintf(file,
            "osg_bounds min_q3=%lld,%lld,%lld max_q3=%lld,%lld,%lld\n",
            static_cast<long long>(result.boundMinXQ3),
            static_cast<long long>(result.boundMinYQ3),
            static_cast<long long>(result.boundMinZQ3),
            static_cast<long long>(result.boundMaxXQ3),
            static_cast<long long>(result.boundMaxYQ3),
            static_cast<long long>(result.boundMaxZQ3));
        std::fprintf(file, "OPENMW_PS3_WP420_OSG_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

#if OPENMW_PS3_OSG_STARTUP_LEVEL >= 4
OpenMWPS3OsgContractResult openmwPs3RunOsgContract()
{
    writeStage("contract_enter");
    OpenMWPS3OsgContractResult result;
    openmwPs3ResetOsgFrontendGlCallCount();
    result.versionPassed = std::strcmp(osgGetVersion(), "3.6.5") == 0 ? 1U : 0U;
    writeStage("version_done");

    const SceneResult scene = runSceneContract();
    writeStage("scene_done");
    result.sceneGraphPassed = scene.sceneGraphPassed;
    result.boundsPassed = scene.boundsPassed;
    result.cullingPassed = scene.cullingPassed;
    result.renderOrderPassed = scene.renderOrderPassed;
    result.visibleBounds = scene.visibleBounds;
    result.culledBounds = scene.culledBounds;
    result.orderedLeaves = scene.orderedLeaves;
    result.boundMinXQ3 = scene.boundsQ3[0];
    result.boundMinYQ3 = scene.boundsQ3[1];
    result.boundMinZQ3 = scene.boundsQ3[2];
    result.boundMaxXQ3 = scene.boundsQ3[3];
    result.boundMaxYQ3 = scene.boundsQ3[4];
    result.boundMaxZQ3 = scene.boundsQ3[5];

    writeStage("thread_init_begin");
    OpenThreads::Thread::Init();
    writeStage("thread_init_done");
    ThreadShared shared;
    writeStage("thread_shared_done");
    ContractThread worker0(shared, 0);
    ContractThread worker1(shared, 1);
    ContractThread worker2(shared, 2);
    const std::array<ContractThread*, sThreadCount> workers
        = { &worker0, &worker1, &worker2 };
    for (ContractThread* worker : workers)
    {
        if (worker->start() == 0)
            ++result.threadsStarted;
        else
            ++result.apiErrors;
    }
    writeStage("thread_start_done");

    writeStage("barrier_begin");
    if (result.threadsStarted == sThreadCount)
        shared.barrier.block();
    else
        shared.barrier.release();
    writeStage("barrier_done");

    bool conditionSignaled = false;
    for (std::uint32_t attempt = 0; attempt < 100000 && !conditionSignaled;
         ++attempt)
    {
        if (shared.mutex.lock() != 0)
        {
            ++result.apiErrors;
            break;
        }
        if (shared.waiting != 0)
        {
            shared.release = 1;
            conditionSignaled = shared.condition.signal() == 0;
        }
        if (shared.mutex.unlock() != 0)
            ++result.apiErrors;
        if (!conditionSignaled)
            OpenThreads::Thread::YieldCurrentThread();
    }
    if (!conditionSignaled)
    {
        if (shared.mutex.lock() == 0)
        {
            shared.release = 1;
            shared.condition.broadcast();
            shared.mutex.unlock();
        }
        ++result.apiErrors;
    }
    writeStage("condition_done");

    for (std::uint32_t index = 0; index < result.threadsStarted; ++index)
    {
        if (workers[index]->join() == 0)
            ++result.threadsJoined;
        else
            ++result.apiErrors;
    }
    writeStage("join_done");

    std::set<std::size_t> threadIds;
    result.threadStartPassed = result.threadsStarted == sThreadCount
            && result.threadsJoined == sThreadCount
        ? 1U
        : 0U;
    result.barrierPassed = 1;
    for (ContractThread* worker : workers)
    {
        result.apiErrors += worker->apiErrors;
        result.threadStartPassed = result.threadStartPassed != 0
                && worker->currentThreadPassed != 0
                && worker->currentThreadId != 0 && worker->threadId != 0
                && worker->processId != 0
            ? 1U
            : 0U;
        result.barrierPassed = result.barrierPassed != 0
                && worker->barrierPassed != 0
            ? 1U
            : 0U;
        threadIds.insert(worker->threadId);
    }
    result.uniqueThreadIds = static_cast<std::uint32_t>(threadIds.size());
    result.threadStartPassed = result.threadStartPassed != 0
            && result.uniqueThreadIds == sThreadCount
        ? 1U
        : 0U;
    result.mutexConditionPassed = conditionSignaled
            && shared.conditionWaitPassed != 0
            && shared.mutexCounter == sThreadCount
        ? 1U
        : 0U;
    result.atomicPassed
        = static_cast<unsigned int>(shared.atomicCounter) == sThreadCount ? 1U : 0U;
    result.glCalls = openmwPs3OsgFrontendGlCallCount();
#ifdef OPENMW_PS3_OSG_FRONTEND_ONLY
    result.frontendOnlyPassed
        = OPENMW_PS3_OSG_FRONTEND_ONLY == 1 && result.glCalls == 0 ? 1U : 0U;
#endif

    result.passed = result.versionPassed != 0
            && result.sceneGraphPassed != 0 && result.boundsPassed != 0
            && result.cullingPassed != 0 && result.renderOrderPassed != 0
            && result.frontendOnlyPassed != 0
            && result.threadStartPassed != 0
            && result.mutexConditionPassed != 0
            && result.barrierPassed != 0 && result.atomicPassed != 0
            && result.apiErrors == 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.versionPassed);
    hashU32(result.semanticHash, result.sceneGraphPassed);
    hashU32(result.semanticHash, result.boundsPassed);
    hashU32(result.semanticHash, result.cullingPassed);
    hashU32(result.semanticHash, result.renderOrderPassed);
    hashU32(result.semanticHash, result.frontendOnlyPassed);
    hashU32(result.semanticHash, result.threadStartPassed);
    hashU32(result.semanticHash, result.mutexConditionPassed);
    hashU32(result.semanticHash, result.barrierPassed);
    hashU32(result.semanticHash, result.atomicPassed);
    hashU32(result.semanticHash, result.threadsStarted);
    hashU32(result.semanticHash, result.threadsJoined);
    hashU32(result.semanticHash, result.uniqueThreadIds);
    hashU32(result.semanticHash, result.visibleBounds);
    hashU32(result.semanticHash, result.culledBounds);
    hashU32(result.semanticHash, result.orderedLeaves);
    hashU32(result.semanticHash, result.glCalls);
    hashU32(result.semanticHash, result.apiErrors);
    hashI64(result.semanticHash, result.boundMinXQ3);
    hashI64(result.semanticHash, result.boundMinYQ3);
    hashI64(result.semanticHash, result.boundMinZQ3);
    hashI64(result.semanticHash, result.boundMaxXQ3);
    hashI64(result.semanticHash, result.boundMaxYQ3);
    hashI64(result.semanticHash, result.boundMaxZQ3);
    return result;
}
#endif

int main()
{
    writeStage("main_enter");
#if OPENMW_PS3_OSG_STARTUP_LEVEL < 4
    bool startupPassed = true;
#if OPENMW_PS3_OSG_STARTUP_LEVEL >= 1
    OpenThreads::Thread::Init();
    OpenThreads::Mutex startupMutex;
    startupPassed = startupMutex.lock() == 0
        && startupMutex.unlock() == 0;
#endif
#if OPENMW_PS3_OSG_STARTUP_LEVEL >= 2
    startupPassed = startupPassed
        && std::strcmp(osgGetVersion(), "3.6.5") == 0;
#endif
#if OPENMW_PS3_OSG_STARTUP_LEVEL >= 3
    const SceneResult startupScene = runSceneContract();
    startupPassed = startupPassed && startupScene.sceneGraphPassed != 0
        && startupScene.boundsPassed != 0
        && startupScene.cullingPassed != 0
        && startupScene.renderOrderPassed != 0;
#endif
    return writeStartupResult(OPENMW_PS3_OSG_STARTUP_LEVEL, startupPassed);
#else
    const OpenMWPS3OsgContractResult result = openmwPs3RunOsgContract();
    std::printf("OPENMW_PS3_WP420_OSG schema=1\n");
    std::printf(
        "osg_result passed=%u version=%u scene=%u bounds=%u culling=%u "
        "order=%u frontend_only=%u thread_start=%u condition=%u "
        "barrier=%u atomic=%u started=%u joined=%u unique_ids=%u "
        "visible=%u culled=%u leaves=%u gl_calls=%u api_errors=%u "
        "hash=%016llx\n",
        result.passed, result.versionPassed, result.sceneGraphPassed,
        result.boundsPassed, result.cullingPassed, result.renderOrderPassed,
        result.frontendOnlyPassed, result.threadStartPassed,
        result.mutexConditionPassed, result.barrierPassed,
        result.atomicPassed, result.threadsStarted, result.threadsJoined,
        result.uniqueThreadIds, result.visibleBounds, result.culledBounds,
        result.orderedLeaves, result.glCalls, result.apiErrors,
        static_cast<unsigned long long>(result.semanticHash));
    std::printf("osg_bounds min_q3=%lld,%lld,%lld max_q3=%lld,%lld,%lld\n",
        static_cast<long long>(result.boundMinXQ3),
        static_cast<long long>(result.boundMinYQ3),
        static_cast<long long>(result.boundMinZQ3),
        static_cast<long long>(result.boundMaxXQ3),
        static_cast<long long>(result.boundMaxYQ3),
        static_cast<long long>(result.boundMaxZQ3));
    writeResult(result);
    std::printf("OPENMW_PS3_WP420_OSG_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
#endif
}
