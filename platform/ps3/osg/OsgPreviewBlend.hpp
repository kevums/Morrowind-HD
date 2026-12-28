#pragma once

#include <osg/BlendEquation>
#include <osg/BlendFunc>

namespace OpenMWPS3::OSG
{
    enum class PreviewBlend { Unsupported, Alpha, Additive };

    // Exact factors emitted by CharacterPreview's SetUpBlendVisitor. These
    // produce premultiplied color with coverage preserved in the target alpha.
    // Admission is additionally restricted to a currently owned preview camera.
    inline PreviewBlend previewBlend(const osg::BlendFunc* blend, const osg::BlendEquation* equation)
    {
        if (!blend || blend->getSourceRGB() != GL_SRC_ALPHA
            || (equation && (equation->getEquationRGB() != GL_FUNC_ADD || equation->getEquationAlpha() != GL_FUNC_ADD)))
            return PreviewBlend::Unsupported;
        if (blend->getDestinationRGB() == GL_ONE_MINUS_SRC_ALPHA
            && blend->getSourceAlpha() == GL_ONE && blend->getDestinationAlpha() == GL_ONE_MINUS_SRC_ALPHA)
            return PreviewBlend::Alpha;
        if (blend->getDestinationRGB() == GL_ONE && blend->getSourceAlpha() == GL_ZERO
            && blend->getDestinationAlpha() == GL_ONE)
            return PreviewBlend::Additive;
        return PreviewBlend::Unsupported;
    }
}
