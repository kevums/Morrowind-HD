#pragma once

#include <osg/Texture2D>
#include <osg/UserDataContainer>
#include <atomic>

namespace OpenMWPS3::OSG
{
    // Separate from the capture: the texture can retain this small completion
    // record without retaining its camera, GPU target or itself in a cycle.
    class LocalMapPublicationState final : public osg::Object
    {
    public:
        enum class Status { Pending, Published, Failed };
        inline static const std::string Name = "OpenMWPS3LocalMapPublication";
        LocalMapPublicationState() { setName(Name); }
        LocalMapPublicationState(const LocalMapPublicationState& other, const osg::CopyOp& copy = osg::CopyOp::SHALLOW_COPY)
            : osg::Object(other, copy), mStatus(other.status()) {}
        META_Object(OpenMWPS3, LocalMapPublicationState)
        Status status() const { return mStatus.load(std::memory_order_acquire); }
        void finish(bool published)
        { mStatus.store(published ? Status::Published : Status::Failed, std::memory_order_release); }
    private:
        std::atomic<Status> mStatus {Status::Pending};
    };

    inline const LocalMapPublicationState* localMapPublicationState(const osg::Texture2D& texture)
    {
        const auto* data = texture.getUserDataContainer();
        return data ? dynamic_cast<const LocalMapPublicationState*>(data->getUserObject(LocalMapPublicationState::Name)) : nullptr;
    }

    inline osg::ref_ptr<LocalMapPublicationState> beginLocalMapPublication(osg::Texture2D& texture)
    {
        osg::ref_ptr<LocalMapPublicationState> state = new LocalMapPublicationState;
        auto* data = texture.getOrCreateUserDataContainer();
        const auto index = data->getUserObjectIndex(LocalMapPublicationState::Name);
        if (index < data->getNumUserObjects()) data->setUserObject(index, state);
        else data->addUserObject(state);
        return state;
    }
}
