#pragma once

#include <array>
#include <cstdio>
#include <typeinfo>
#include <osg/Geometry>
#include <osg/Image>
#include <osg/Program>
#include <osg/State>
#include <osg/Texture2D>
#include <osgUtil/RenderLeaf>

#include "OsgRenderLeafBridge.hpp"
#include "../renderer/NearbyRenderDiagnostic.hpp"

namespace OpenMWPS3::OSG
{
    inline std::array<char, 161> nearbyDiagnosticName(const char* source)
    {
        std::array<char, 161> name {};
        std::snprintf(name.data(), name.size(), "%s", source != nullptr && *source != '\0' ? source : "none");
        for (char& c : name)
            if (c != '\0' && (static_cast<unsigned char>(c) <= 32 || c == '='))
                c = '_';
        return name;
    }

    inline const osg::StateAttribute* nearbyAttribute(const osg::State::AttributeMap& map,
        osg::StateAttribute::Type type)
    {
        const auto found = map.find(osg::StateAttribute::TypeMemberPair(type, 0));
        return found != map.end() && !found->second.attributeVec.empty()
            ? found->second.attributeVec.back().first : nullptr;
    }

    inline void traceNearbyRejection(const Rejection& rejection, osg::State& state, bool mainScene)
    {
        auto& diagnostic = Renderer::nearbyRenderDiagnostic;
        if (!mainScene || !diagnostic.active.load() || diagnostic.mainTerrainFrames.load() == 0)
            return;
        const auto* leaf = rejection.leaf;
        const auto* drawable = leaf != nullptr ? leaf->_drawable.get() : nullptr;
        const auto* geometry = drawable != nullptr ? drawable->asGeometry() : nullptr;
        const auto* bin = rejection.bin;
        const auto* callback = bin != nullptr ? bin->getDrawCallback() : nullptr;
        const auto detail = diagnostic.reserveRejectionDetail({ static_cast<std::uint32_t>(rejection.reason),
            drawable, callback != nullptr ? &typeid(*callback) : nullptr, bin != nullptr ? bin->getBinNum() : 0 });
        if (detail == 0)
            return;
        const auto name = nearbyDiagnosticName(drawable != nullptr ? drawable->getName().c_str() : nullptr);
        const auto binName = nearbyDiagnosticName(bin != nullptr ? bin->getName().c_str() : nullptr);
        const auto callbackName = nearbyDiagnosticName(callback != nullptr ? typeid(*callback).name() : nullptr);
        std::printf("OPENMW_PS3_WP1299_REJECTED_LEAF schema=1 detail=%u frame=%u reason=%u "
            "leaf=%p drawable=%p class=%s name=%s dynamic=%u positions=%u primitives=%u "
            "bin=%d bin_name=%s callback=%s\n", detail, diagnostic.frame.load(),
            static_cast<unsigned int>(rejection.reason), static_cast<const void*>(leaf),
            static_cast<const void*>(drawable), drawable != nullptr ? drawable->className() : "none", name.data(),
            leaf != nullptr && leaf->_dynamic ? 1U : 0U,
            geometry != nullptr && geometry->getVertexArray() != nullptr ? geometry->getVertexArray()->getNumElements() : 0,
            geometry != nullptr ? geometry->getNumPrimitiveSets() : 0,
            bin != nullptr ? bin->getBinNum() : 0, binName.data(), callbackName.data());
        // A bin rejection does not have a resolved leaf state stack.
        if (leaf == nullptr)
            return;
        unsigned int level = 0;
        for (const auto* set : state.getStateSetStack())
        {
            if (++level > 16)
                break;
            if (set == nullptr || set->getName().empty())
                continue;
            const auto setName = nearbyDiagnosticName(set->getName().c_str());
            std::printf("OPENMW_PS3_WP1299_REJECTED_STATE schema=1 detail=%u level=%u name=%s\n",
                detail, level, setName.data());
        }
        const auto* program = dynamic_cast<const osg::Program*>(nearbyAttribute(state.getAttributeMap(), osg::StateAttribute::PROGRAM));
        const auto programName = nearbyDiagnosticName(program != nullptr ? program->getName().c_str() : nullptr);
        std::printf("OPENMW_PS3_WP1299_REJECTED_PROGRAM schema=1 detail=%u program=%p name=%s shaders=%u\n",
            detail, static_cast<const void*>(program), programName.data(), program != nullptr ? program->getNumShaders() : 0);
        const auto& textures = state.getTextureAttributeMapList();
        const auto& modes = state.getTextureModeMapList();
        for (unsigned int unit = 0; unit < textures.size() && unit < 16; ++unit)
        {
            const auto* attribute = nearbyAttribute(textures[unit], osg::StateAttribute::TEXTURE);
            if (attribute == nullptr)
                continue;
            const auto* texture = dynamic_cast<const osg::Texture2D*>(attribute);
            const auto* image = texture != nullptr ? texture->getImage() : nullptr;
            const auto source = nearbyDiagnosticName(image != nullptr ? image->getFileName().c_str() : nullptr);
            int mode = -1;
            if (unit < modes.size())
            {
                const auto found = modes[unit].find(GL_TEXTURE_2D);
                if (found != modes[unit].end() && !found->second.valueVec.empty())
                    mode = static_cast<int>(found->second.valueVec.back());
            }
            std::printf("OPENMW_PS3_WP1299_REJECTED_TEXTURE schema=1 detail=%u unit=%u texture=%p class=%s "
                "mode=%d width=%d height=%d source=%s\n", detail, unit, static_cast<const void*>(attribute),
                attribute->className(), mode, image != nullptr ? image->s() : 0, image != nullptr ? image->t() : 0, source.data());
        }
    }
}
