#include <components/esm3/infoorder.hpp>
#include <components/esm3/loadinfo.hpp>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <stdexcept>
#include <vector>

namespace { bool counting = false; std::size_t allocations = 0; }
void* operator new(std::size_t size)
{
    if (counting) ++allocations;
    if (void* p = std::malloc(size ? size : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t) noexcept { std::free(p); }

namespace
{
    using Info = ESM::DialInfo;
    using Order = ESM::InfoOrder<Info>;
    void require(bool value, const char* why) { if (!value) throw std::runtime_error(why); }
    ESM::RefId id(unsigned int n) { return n ? ESM::RefId::generated(n) : ESM::RefId{}; }
    Info makeInfo(unsigned int n, unsigned int prev)
    {
        Info info{};
        info.mId = id(n); info.mPrev = id(prev); info.mNext = id(n + 1);
        info.mActor = id(5000 + n); info.mRace = id(6000 + n); info.mClass = id(7000 + n);
        info.mFaction = id(8000 + n); info.mPcFaction = id(9000 + n); info.mCell = id(10000 + n);
        info.mData.mJournalIndex = n * 10;
        info.mQuestStatus = n % 3 ? Info::QS_Finished : Info::QS_Name;
        info.mFactionLess = n % 2;
        info.mResponse = "Response preserves case and punctuation: " + std::to_string(n);
        info.mSound = "sound/dialogue/voice_" + std::to_string(n) + ".mp3";
        info.mResultScript = "set variable_with_a_long_name to " + std::to_string(n);
        ESM::DialogueCondition condition;
        condition.mVariable = "journal_variable_with_a_long_name_" + std::to_string(n);
        condition.mValue = static_cast<int32_t>(n);
        condition.mFunction = ESM::DialogueCondition::Function_Journal;
        condition.mComparison = ESM::DialogueCondition::Comp_Ge;
        info.mSelects.push_back(condition);
        condition.mValue = float(n) / 4;
        info.mSelects.push_back(condition);
        return info;
    }
    bool equal(const Info& a, const Info& b)
    {
        if (a.mId != b.mId || a.mPrev != b.mPrev || a.mNext != b.mNext
            || a.mActor != b.mActor || a.mRace != b.mRace || a.mClass != b.mClass
            || a.mFaction != b.mFaction || a.mPcFaction != b.mPcFaction || a.mCell != b.mCell
            || a.mResponse != b.mResponse || a.mSound != b.mSound || a.mResultScript != b.mResultScript
            || a.mQuestStatus != b.mQuestStatus || a.mFactionLess != b.mFactionLess
            || a.mData.mJournalIndex != b.mData.mJournalIndex || a.mSelects.size() != b.mSelects.size()) return false;
        for (std::size_t i=0; i<a.mSelects.size(); ++i)
        {
            const auto& x=a.mSelects[i]; const auto& y=b.mSelects[i];
            if (x.mVariable != y.mVariable || x.mValue != y.mValue || x.mFunction != y.mFunction
                || x.mComparison != y.mComparison || x.mIndex != y.mIndex) return false;
        }
        return true;
    }
}

int main()
{
    try
    {
#if defined(__PSL1GHT__)
        constexpr bool transferred = true;
#else
        constexpr bool transferred = false;
#endif
        std::size_t totalInfos=0, totalAllocations=0;
        for (unsigned int count : {0u, 1u, 3u, 37u, 4096u})
        {
            Order order;
            for (unsigned int n=1; n<=count; ++n) order.insertInfo(makeInfo(n,n-1), false);
            // Same-ID overrides, moved INFOs, deletion, and restoration of a deleted INFO.
            for (unsigned int n=7; n<=count; n+=7) order.insertInfo(makeInfo(n,n-1), true);
            if (count>=3)
            {
                order.insertInfo(makeInfo(2,3), true);
                order.insertInfo(makeInfo(2,3), false);
            }
            order.removeDeleted();
            auto expected = order.getOrderedInfo();
            std::vector<const Info*> nodes;
            for (const auto& info : order.getOrderedInfo()) nodes.push_back(&info);
            std::list<Info> destination{makeInfo(99999,0)};
            allocations=0; counting=true;
            order.extractOrderedInfo(destination);
            counting=false; totalAllocations+=allocations;
            require(destination.size()==expected.size(), "destination was not replaced exactly");
            auto reference=expected.begin(); std::size_t index=0;
            for (const auto& info : destination)
            {
                require(equal(info,*reference++), "ordered INFO fields changed");
                require(transferred ? &info==nodes[index] : &info!=nodes[index], "ownership path differs");
                ++index;
            }
            require(transferred ? order.getOrderedInfo().empty() : order.getOrderedInfo().size()==expected.size(),
                "construction list lifetime differs");
            // The legacy assignment may reuse the one pre-existing destination
            // node and its string/vector capacities for a single-INFO case.
            require(transferred ? allocations==0 : (expected.size()<=1 || allocations>0), "allocation contract differs");
            totalInfos+=destination.size();
        }
        require(transferred || totalAllocations>0, "legacy control did not allocate");
        std::printf("{\"cases\":5,\"infos_checked\":%zu,\"extraction_allocations\":%zu,\"transferred\":%s,\"passed\":true}\n",
            totalInfos,totalAllocations,transferred?"true":"false");
        return 0;
    }
    catch (const std::exception& e)
    {
        counting=false; std::fprintf(stderr,"WP1296: %s\n",e.what()); return 1;
    }
}
