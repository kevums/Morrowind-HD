#pragma once

#include "../renderer/NativePreviewTargets.hpp"
#include <osg/Texture2D>
#include <osg/UserDataContainer>

namespace OpenMWPS3::OSG
{
    class PreviewTexture final : public osg::Object
    {
    public:
        inline static const std::string Name = "OpenMWPS3PreviewTexture";
        PreviewTexture() { setName(Name); }
        PreviewTexture(const PreviewTexture& other, const osg::CopyOp& copy = osg::CopyOp::SHALLOW_COPY)
            : osg::Object(other, copy), owner(other.owner) {}
        META_Object(OpenMWPS3, PreviewTexture)
        Renderer::NativePreviewLease owner;
    };

    inline const PreviewTexture* previewTexture(const osg::Texture2D* texture)
    {
        const auto* data = texture ? texture->getUserDataContainer() : nullptr;
        return data ? dynamic_cast<const PreviewTexture*>(data->getUserObject(PreviewTexture::Name)) : nullptr;
    }

    inline osg::ref_ptr<PreviewTexture> installPreviewTexture(osg::Texture2D& texture)
    {
        const auto width = texture.getTextureWidth(), height = texture.getTextureHeight();
        if (width <= 0 || height <= 0 || !Renderer::validPreviewDimensions(width, height)) return {};
        osg::ref_ptr<PreviewTexture> state = new PreviewTexture;
        state->owner = std::make_shared<Renderer::NativePreviewOwner>(
            reinterpret_cast<std::uintptr_t>(&texture), width, height);
        auto* data = texture.getOrCreateUserDataContainer();
        const auto index = data->getUserObjectIndex(PreviewTexture::Name);
        if (index < data->getNumUserObjects()) data->setUserObject(index, state);
        else data->addUserObject(state);
        return state;
    }

    inline bool previewTextureMatches(const PreviewTexture& state, const osg::Texture2D& texture)
    {
        return state.owner && state.owner->textureIdentity == reinterpret_cast<std::uintptr_t>(&texture)
            && state.owner->width == texture.getTextureWidth() && state.owner->height == texture.getTextureHeight()
            && Renderer::validPreviewDimensions(state.owner->width, state.owner->height);
    }
}
