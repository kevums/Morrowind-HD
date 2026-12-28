#include <platform/ps3/world/StartupReferenceCache.hpp>
#include <components/misc/strings/algorithm.hpp>
#include <algorithm>
#include <cassert>
#include <memory>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

using Cache = OpenMWPS3::World::StartupReferenceCache;
namespace Debug { constexpr int Error = 1; }
static unsigned errors = 0;
struct Log
{
    explicit Log(int) { ++errors; }
    template<class T> Log& operator<<(const T&) { return *this; }
};

// Deterministic reader adapters exercise the actual retained lookup/probe
// functions extracted by the checker. These are not a game or disk benchmark.
namespace ESM
{
    struct StringRefId { std::string value; const std::string& getValue() const { return value; } };
    struct RefId
    {
        StringRefId value;
        RefId(std::string name = "") : value{std::move(name)} {}
        template<class T> const T* getIf() const { return &value; }
        bool operator==(std::string_view rhs) const { return Misc::StringUtils::ciEqual(value.value, rhs); }
        bool operator==(const RefId& rhs) const { return *this == std::string_view(rhs.value.value); }
    };
    struct RefNum
    {
        std::uint32_t mIndex = 0;
        int mContentFile = -1;
        bool operator==(const RefNum&) const = default;
    };
    struct Ref { std::string id; std::uint32_t number = 0; bool deleted = false, moved = false, hasName = true; };
    struct Context { unsigned index = 0; std::vector<Ref> refs; bool fail = false; };
    struct ESMReader
    {
        const Context* context = nullptr;
        std::size_t cursor = 0;
        std::uint64_t probes = 0;
        std::vector<int> parents{0,1};
        bool hasMoreSubs() { ++probes; return cursor < context->refs.size(); }
        bool isNextSub(const char* tag)
        {
            if (std::string_view(tag) == "MVRF") return context->refs[cursor].moved;
            assert(std::string_view(tag) == "NAME"); return context->refs[cursor].hasName;
        }
        bool peekNextSub(const char* tag) { assert(std::string_view(tag) == "FRMR"); return true; }
        RefNum getFormId() const { return {context->refs[cursor].number, -1}; }
        std::string_view getHStringView() const { return context->refs[cursor].id; }
        const auto& getParentFileIndices() const { return parents; }
        int getIndex() const { return context->index; }
    };
    struct ReadersCache
    {
        using BusyItem = std::shared_ptr<ESMReader>;
        BusyItem reader = std::make_shared<ESMReader>();
        BusyItem get(std::size_t) { return reader; }
    };
    struct MovedCellRef {};
    struct Lease { RefId mRefID; };
    struct Cell
    {
        std::vector<Context> mContextList;
        std::vector<RefNum> mMovedRefs;
        std::vector<std::pair<Lease, bool>> mLeasedRefs;
        void restore(ESMReader& reader, std::size_t index) const
        {
            if (mContextList[index].fail) throw std::runtime_error("injected restore failure");
            reader.context = &mContextList[index]; reader.cursor = 0;
        }
        const char* getDescription() const { return "test cell"; }
        static bool getNextMVRF(ESMReader&, MovedCellRef&) { return true; }
        static bool probeNextRef(ESMReader&, const RefId&, RefNum&, bool&, bool&, bool&);
        static bool controlProbe(ESMReader&, const RefId&, RefNum&, bool&, bool&, bool&);
    };
    void skipLoadCellRef(ESMReader& reader) { ++reader.cursor; }
    void skipLoadCellRefData(ESMReader& reader, bool& deleted)
    {
        deleted = reader.context->refs[reader.cursor].deleted; ++reader.cursor;
    }
    // Exact retained adjustRefNum, original probe and candidate probe.
#include "probe-functions.inc"
}

// Exact original/candidate containsRefIdWithoutCaching, renamed only.
#include "lookup-functions.inc"

static std::uint64_t checks = 0;
static bool compare(const ESM::Cell& cell, const std::string& name)
{
    ESM::ReadersCache a,b;
    const bool expected = controlLookup(cell,a,ESM::RefId(name));
    const bool actual = candidateLookup(cell,b,ESM::RefId(name));
    assert(actual == expected); ++checks; return actual;
}

int main()
{
    for (unsigned a=0;a<256;++a) for (unsigned b=0;b<256;++b)
    {
        const char x=static_cast<char>(a),y=static_cast<char>(b);
        const std::string_view sx(&x,1),sy(&y,1);
        if (Misc::StringUtils::ciEqual(sx,sy)) assert(Cache::fingerprint(sx)==Cache::fingerprint(sy));
    }
    assert(Cache::fingerprint(std::string_view("A\0Z",3))==Cache::fingerprint(std::string_view("a\0z",3)));
    Cache::Entry saturated;
    for (auto& word:saturated.bits) word=~std::uint32_t(0);
    for (unsigned n=0;n<65536;++n) assert(Cache::maybe(saturated,n));

    ESM::Cell edge;
    edge.mContextList={{0,{{"Early",1},{"Late",2},{"Deleted",3,true},{"Moved",4,false,true},{"Hidden",5,false,false,false},{"MoveList",6}}},
        {2,{{"Override",0x01000007u},{"Duplicate",8},{"Duplicate",9,true}}}};
    edge.mMovedRefs.push_back({6,0});
    edge.mLeasedRefs={{{ESM::RefId("Leased")},false},{{ESM::RefId("DeletedLease")},true}};
    auto& cache=OpenMWPS3::World::startupReferenceCache();
    // Inactive behavior, early-return partial filters, complete negatives,
    // deletion/movement and every context are checked against the old functions.
    assert(compare(edge,"Early"));
    {
        Cache::Scope scope(cache);
        assert(compare(edge,"Early"));
        assert(cache.stats().published==0 && cache.stats().abandoned==1);
        assert(compare(edge,"Late"));
        assert(!compare(edge,"Absent"));
        assert(cache.stats().published==1);
        for (const auto* id: {"EARLY","late","Deleted","Moved","MoveList","Hidden","Override","Duplicate","Leased","DeletedLease","Absent"}) compare(edge,id);
        edge.mLeasedRefs.push_back({{ESM::RefId("NewLease")},false});
        assert(compare(edge,"NewLease")); // Leases must remain live after a negative filter is published.
        edge.mMovedRefs.clear();
        assert(compare(edge,"MoveList")); // Filter included names even when the move-list excluded them.
        const auto published=cache.stats().published;
        edge.mContextList.push_back({1,{{"AddedContext",10}}});
        assert(compare(edge,"AddedContext"));
        assert(cache.stats().published==published);
    }
    assert(!cache.active());
    {
        Cache::Scope scope(cache);
        edge.mContextList[0].fail=true;
        assert(!compare(edge,"Unknown"));
        assert(cache.stats().published==0 && cache.stats().errors==1);
        edge.mContextList[0].fail=false;
        assert(compare(edge,"Late"));
    }
    Cache failed([]() -> Cache::Entry* { errno=ENOMEM; return nullptr; });
    errno=EDOM;
    {
        Cache::Scope scope(failed); assert(errno==EDOM && !failed.stats().allocated);
        Cache::Probe probe(failed,&edge,nullptr,0,"Unknown");
        assert(!probe.definitelyAbsent()); failed.observe("ignored"); probe.complete();
    }
    assert(errno==EDOM && !failed.active());

    // Nested probes deliberately use the original scan, avoiding a cache-slot
    // replacement while an outer collector has a live pointer to that slot.
    {
        Cache::Scope scope(cache);
        { Cache::Probe outer(cache,&edge,nullptr,0,"absent"); cache.observe("outer");
          { Cache::Probe nested(cache,&edge,nullptr,0,"nested"); assert(!nested.definitelyAbsent()); cache.observe("nested"); nested.complete(); }
          outer.complete(); }
        assert(cache.stats().names==1 && cache.stats().queries==1);
        Cache::Probe hit(cache,&edge,nullptr,0,"OUTER"); assert(!hit.definitelyAbsent());
    }

    std::mt19937 rng(1413);
    std::vector<ESM::Cell> cells(256);
    for (unsigned c=0;c<cells.size();++c)
    {
        cells[c].mContextList.resize(2);
        for (unsigned i=0;i<40;++i)
        {
            ESM::Ref ref{"id"+std::to_string(rng()%800),i+1,(rng()%7)==0,(rng()%11)==0,(rng()%13)!=0};
            cells[c].mContextList[i%2].index=i%2;
            cells[c].mContextList[i%2].refs.push_back(ref);
        }
    }
    std::uint64_t oldReads=0,newReads=0;
    {
        Cache::Scope scope(cache);
        for (unsigned q=0;q<500;++q) for (const auto& cell:cells)
        {
            ESM::ReadersCache a,b;
            const ESM::RefId id("id"+std::to_string(rng()%1000));
            assert(controlLookup(cell,a,id)==candidateLookup(cell,b,id)); ++checks;
            oldReads+=a.reader->probes; newReads+=b.reader->probes;
        }
        assert(cache.stats().negatives>100000 && newReads<oldReads/5);
    }
    // Force table collisions using actual distinct addresses; lost hints may
    // increase scans but cannot suppress a reference in either colliding cell.
    std::vector<ESM::Cell> collisionCells(Cache::Slots+1);
    std::vector<const ESM::Cell*> slots(Cache::Slots,nullptr);
    const ESM::Cell* first=nullptr; const ESM::Cell* second=nullptr;
    for (auto& cell:collisionCells)
    {
        cell.mContextList={{0,{{"Present",1}}}};
        auto& previous=slots[Cache::slot(&cell)];
        if (previous) {first=previous;second=&cell;break;} previous=&cell;
    }
    assert(first && second);
    { Cache::Scope scope(cache); for(unsigned i=0;i<100;++i)
      { assert(!compare(*first,"Missing"));assert(!compare(*second,"Missing"));assert(compare(*first,"Present"));assert(compare(*second,"Present")); }
      assert(cache.stats().collisions>0); }
    try { Cache::Scope scope(cache); throw 1; } catch (int) {}
    assert(!cache.active());
    std::printf("WP1413_CACHE_HOST_PASS checks=%llu old_probes=%llu candidate_probes=%llu capacity_bytes=%zu allocation_fallback=1 scope_release=1 nested_fallback=1 deleted_moved_leased=1 errors=1 collisions=1\n",
        static_cast<unsigned long long>(checks),static_cast<unsigned long long>(oldReads),
        static_cast<unsigned long long>(newReads),sizeof(Cache::Entry)*Cache::Slots);
}
