#include <cassert>
#include <string>
#include <vector>
#include <components/esm3/loaddial.hpp>

static ESM::DialInfo info(unsigned id, unsigned previous, const char* response)
{
    ESM::DialInfo r {};
    r.mId = ESM::RefId::generated(id);
    if (previous) r.mPrev = ESM::RefId::generated(previous);
    r.mResponse = response;
    r.mResultScript = std::string(200, 's');
    return r;
}

int main()
{
    ESM::Dialogue d {};
    d.mInfoOrder.insertInfo(info(1, 0, "base"), false);
    d.mInfoOrder.insertInfo(info(2, 1, "removed"), true);
    d.mInfoOrder.insertInfo(info(3, 2, "expansion"), false);
    d.mInfoOrder.insertInfo(info(1, 0, "patched"), false);
    d.setUp();
    assert(d.mInfoOrder.getOrderedInfo().empty());
    assert(d.mInfo.size() == 2);
    auto it = d.mInfo.begin();
    assert(it->mId == ESM::RefId::generated(1) && it->mResponse == "patched");
    ++it;
    assert(it->mId == ESM::RefId::generated(3) && it->mResponse == "expansion");
    assert(it->mResultScript == std::string(200, 's'));
    auto* stable = &d.mInfo.front();
    d.setUp();
    assert(d.mInfo.size() == 2 && &d.mInfo.front() == stable);
    ESM::Dialogue deleted {};
    deleted.mInfoOrder.insertInfo(info(4, 0, "deleted"), true);
    deleted.setUp(); deleted.setUp();
    assert(deleted.mInfo.empty() && deleted.mInfoOrder.getOrderedInfo().empty());
    ESM::Dialogue empty {};
    empty.setUp();
    assert(empty.mInfo.empty());
}
