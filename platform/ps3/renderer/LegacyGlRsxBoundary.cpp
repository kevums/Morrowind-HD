#if !defined(__PSL1GHT__)
#error "The legacy GL/RSX boundary is only for PSL1GHT Cell builds"
#endif

#include "LegacyGlRsxBoundary.hpp"

#include "../compat/LegacyGlAbi.hpp"

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>

namespace OpenMWPS3::Renderer
{
    namespace
    {
        constexpr std::size_t MaxTextures = 256;
        constexpr std::size_t MaxIntegerStates = 32;
        constexpr GLenum MaxTexture3DSize = 0x8073;
        constexpr GLenum MaxArrayTextureLayers = 0x88ff;

        enum RejectBit : std::uint32_t
        {
            RejectClear = 1U << 0,
            RejectDrawArrays = 1U << 1,
            RejectDrawElements = 1U << 2,
            RejectTextureUpload = 1U << 3,
            RejectTextureCopy = 1U << 4,
            RejectReadPixels = 1U << 5,
            RejectGetTextureImage = 1U << 6,
        };

        struct TextureState
        {
            GLenum target = 0;
            GLint internalFormat = 0;
            GLsizei width = 0;
            GLsizei height = 0;
            GLint wrapS = GL_REPEAT;
            GLint wrapT = GL_REPEAT;
            GLint minFilter = GL_NEAREST_MIPMAP_LINEAR;
            GLint magFilter = GL_LINEAR;
            bool alive = false;
        };

        struct IntegerState
        {
            GLenum name = 0;
            GLint value = 0;
            bool assigned = false;
        };

        struct BoundaryState
        {
            LegacyGlCommandSink* sink = nullptr;
            LegacyGlBoundaryStats stats {};
            std::array<TextureState, MaxTextures> textures {};
            std::array<IntegerState, MaxIntegerStates> integers {};
            std::array<GLint, 4> viewport { 0, 0, 1280, 720 };
            std::array<GLint, 4> scissor { 0, 0, 1280, 720 };
            std::array<GLboolean, 4> colorMask {
                GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE };
            std::array<GLfloat, 4> clearColor { 0.f, 0.f, 0.f, 0.f };
            GLdouble clearDepth = 1.0;
            GLuint clearStencil = 0;
            GLuint boundTexture1D = 0;
            GLuint boundTexture2D = 0;
            GLuint nextTexture = 1;
            GLenum error = GL_NO_ERROR;
            GLenum depthFunction = GL_LESS;
            GLenum cullMode = GL_BACK;
            GLenum frontWinding = GL_CCW;
            GLenum drawBuffer = GL_BACK;
            GLenum readBuffer = GL_BACK;
            GLenum blendSource = GL_ONE;
            GLenum blendDestination = GL_ZERO;
            GLboolean depthMask = GL_TRUE;
            GLboolean blend = GL_FALSE;
            GLboolean cullFace = GL_FALSE;
            GLboolean depthTest = GL_FALSE;
            GLboolean scissorTest = GL_FALSE;
            GLboolean stencilTest = GL_FALSE;
            GLboolean polygonOffsetFill = GL_FALSE;
            std::uint32_t rejectedMask = 0;
        };

        BoundaryState& state()
        {
            static BoundaryState value;
            return value;
        }

        void setError(GLenum value)
        {
            if (state().error == GL_NO_ERROR)
                state().error = value;
        }

        void reject(std::uint32_t bit, const char* operation, const char* reason)
        {
            BoundaryState& value = state();
            ++value.stats.rejectedCommands;
            setError(GL_INVALID_OPERATION);
            if ((value.rejectedMask & bit) == 0)
            {
                value.rejectedMask |= bit;
                std::printf("OPENMW_PS3_LEGACY_GL_REJECT op=%s reason=%s\n",
                    operation, reason);
            }
        }

        GLboolean* capability(GLenum value)
        {
            BoundaryState& current = state();
            switch (value)
            {
                case GL_BLEND: return &current.blend;
                case GL_CULL_FACE: return &current.cullFace;
                case GL_DEPTH_TEST: return &current.depthTest;
                case GL_SCISSOR_TEST: return &current.scissorTest;
                case GL_STENCIL_TEST: return &current.stencilTest;
                case GL_POLYGON_OFFSET_FILL: return &current.polygonOffsetFill;
                default: return nullptr;
            }
        }

        GLuint* boundTexture(GLenum target)
        {
            if (target == GL_TEXTURE_1D)
                return &state().boundTexture1D;
            if (target == GL_TEXTURE_2D)
                return &state().boundTexture2D;
            return nullptr;
        }

        TextureState* currentTexture(GLenum target)
        {
            GLuint* const binding = boundTexture(target);
            if (binding == nullptr || *binding == 0 || *binding >= MaxTextures)
                return nullptr;
            return &state().textures[*binding];
        }

        void assignInteger(GLenum name, GLint value)
        {
            BoundaryState& current = state();
            IntegerState* empty = nullptr;
            for (IntegerState& entry : current.integers)
            {
                if (entry.assigned && entry.name == name)
                {
                    entry.value = value;
                    return;
                }
                if (!entry.assigned && empty == nullptr)
                    empty = &entry;
            }
            if (empty == nullptr)
            {
                setError(GL_OUT_OF_MEMORY);
                return;
            }
            *empty = { name, value, true };
        }

        bool queryInteger(GLenum name, GLint& output)
        {
            for (const IntegerState& entry : state().integers)
            {
                if (entry.assigned && entry.name == name)
                {
                    output = entry.value;
                    return true;
                }
            }
            return false;
        }

        bool forwardViewport()
        {
            BoundaryState& current = state();
            if (current.sink == nullptr)
                return true;
            const bool passed = current.sink->setViewport(current.viewport[0],
                current.viewport[1], current.viewport[2], current.viewport[3]);
            if (passed)
                ++current.stats.forwardedCommands;
            return passed;
        }

        bool forwardScissor()
        {
            BoundaryState& current = state();
            if (current.sink == nullptr)
                return true;
            const bool passed = current.sink->setScissor(current.scissor[0],
                current.scissor[1], current.scissor[2], current.scissor[3],
                current.scissorTest == GL_TRUE);
            if (passed)
                ++current.stats.forwardedCommands;
            return passed;
        }

        void describeTexture(GLenum target, GLint level, GLint internalFormat,
            GLsizei width, GLsizei height)
        {
            if (level != 0 || width < 0 || height < 0)
            {
                setError(GL_INVALID_VALUE);
                return;
            }
            TextureState* const texture = currentTexture(target);
            if (texture == nullptr)
            {
                setError(GL_INVALID_OPERATION);
                return;
            }
            texture->target = target;
            texture->internalFormat = internalFormat;
            texture->width = width;
            texture->height = height;
        }
    }

    void installLegacyGlCommandSink(LegacyGlCommandSink* sink)
    {
        state().sink = sink;
        if (sink != nullptr && (!forwardViewport() || !forwardScissor()))
            setError(GL_INVALID_OPERATION);
    }

    LegacyGlCommandSink* legacyGlCommandSink()
    {
        return state().sink;
    }

    void resetLegacyGlBoundary()
    {
        LegacyGlCommandSink* const sink = state().sink;
        state() = {};
        state().sink = sink;
    }

    LegacyGlBoundaryStats legacyGlBoundaryStats()
    {
        return state().stats;
    }
}

extern "C"
{
    void APIENTRY glClear(GLbitfield mask)
    {
        using namespace OpenMWPS3::Renderer;
        auto& current = state();
        if (current.sink == nullptr
            || !current.sink->clear(mask, current.clearColor.data(),
                current.clearDepth, current.clearStencil))
        {
            reject(RejectClear, "glClear", "native_command_sink_required");
            return;
        }
        ++current.stats.forwardedCommands;
    }

    void APIENTRY glClearColor(GLfloat r, GLfloat g, GLfloat b, GLfloat a)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.clearColor = { r, g, b, a };
        ++current.stats.stateAssignments;
    }

    void APIENTRY glClearDepth(GLdouble depth)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.clearDepth = std::clamp(depth, 0.0, 1.0);
        ++current.stats.stateAssignments;
    }

    void APIENTRY glClearStencil(GLint stencil)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.clearStencil = static_cast<GLuint>(stencil);
        ++current.stats.stateAssignments;
    }

    void APIENTRY glColorMask(GLboolean r, GLboolean g, GLboolean b, GLboolean a)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.colorMask = { r, g, b, a };
        ++current.stats.stateAssignments;
    }

    void APIENTRY glDepthMask(GLboolean enabled)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.depthMask = enabled != GL_FALSE ? GL_TRUE : GL_FALSE;
        ++current.stats.stateAssignments;
    }

    void APIENTRY glEnable(GLenum capabilityName)
    {
        using namespace OpenMWPS3::Renderer;
        GLboolean* const value = capability(capabilityName);
        if (value == nullptr)
        {
            setError(GL_INVALID_ENUM);
            return;
        }
        *value = GL_TRUE;
        ++state().stats.stateAssignments;
        if (capabilityName == GL_SCISSOR_TEST && !forwardScissor())
            setError(GL_INVALID_OPERATION);
    }

    void APIENTRY glDisable(GLenum capabilityName)
    {
        using namespace OpenMWPS3::Renderer;
        GLboolean* const value = capability(capabilityName);
        if (value == nullptr)
        {
            setError(GL_INVALID_ENUM);
            return;
        }
        *value = GL_FALSE;
        ++state().stats.stateAssignments;
        if (capabilityName == GL_SCISSOR_TEST && !forwardScissor())
            setError(GL_INVALID_OPERATION);
    }

    void APIENTRY glDepthFunc(GLenum function)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.depthFunction = function;
        ++current.stats.stateAssignments;
    }

    void APIENTRY glDepthRange(GLdouble nearValue, GLdouble farValue)
    {
        using namespace OpenMWPS3::Renderer;
        assignInteger(GL_DEPTH_RANGE, static_cast<GLint>(nearValue * 65535.0));
        assignInteger(GL_DEPTH_RANGE + 1U, static_cast<GLint>(farValue * 65535.0));
        ++state().stats.stateAssignments;
    }

    void APIENTRY glCullFace(GLenum mode)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.cullMode = mode;
        ++current.stats.stateAssignments;
    }

    void APIENTRY glFrontFace(GLenum winding)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.frontWinding = winding;
        ++current.stats.stateAssignments;
    }

    void APIENTRY glBlendFunc(GLenum source, GLenum destination)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.blendSource = source;
        current.blendDestination = destination;
        ++current.stats.stateAssignments;
    }

    void APIENTRY glViewport(GLint x, GLint y, GLsizei width, GLsizei height)
    {
        using namespace OpenMWPS3::Renderer;
        if (width < 0 || height < 0)
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        state().viewport = { x, y, width, height };
        ++state().stats.stateAssignments;
        if (!forwardViewport())
            setError(GL_INVALID_OPERATION);
    }

    void APIENTRY glScissor(GLint x, GLint y, GLsizei width, GLsizei height)
    {
        using namespace OpenMWPS3::Renderer;
        if (width < 0 || height < 0)
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        state().scissor = { x, y, width, height };
        ++state().stats.stateAssignments;
        if (!forwardScissor())
            setError(GL_INVALID_OPERATION);
    }

    void APIENTRY glDrawBuffer(GLenum buffer)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.drawBuffer = buffer;
        ++current.stats.stateAssignments;
    }

    void APIENTRY glReadBuffer(GLenum buffer)
    {
        auto& current = OpenMWPS3::Renderer::state();
        current.readBuffer = buffer;
        ++current.stats.stateAssignments;
    }

    void APIENTRY glPixelStorei(GLenum name, GLint value)
    {
        OpenMWPS3::Renderer::assignInteger(name, value);
        ++OpenMWPS3::Renderer::state().stats.stateAssignments;
    }

    void APIENTRY glStencilMask(GLuint mask)
    {
        OpenMWPS3::Renderer::assignInteger(GL_STENCIL_WRITEMASK,
            static_cast<GLint>(mask));
        ++OpenMWPS3::Renderer::state().stats.stateAssignments;
    }

    void APIENTRY glStencilFunc(GLenum function, GLint reference, GLuint mask)
    {
        using namespace OpenMWPS3::Renderer;
        assignInteger(GL_STENCIL_FUNC, static_cast<GLint>(function));
        assignInteger(GL_STENCIL_REF, reference);
        assignInteger(GL_STENCIL_VALUE_MASK, static_cast<GLint>(mask));
        ++state().stats.stateAssignments;
    }

    void APIENTRY glStencilOp(GLenum fail, GLenum depthFail, GLenum depthPass)
    {
        using namespace OpenMWPS3::Renderer;
        assignInteger(GL_STENCIL_FAIL, static_cast<GLint>(fail));
        assignInteger(GL_STENCIL_PASS_DEPTH_FAIL, static_cast<GLint>(depthFail));
        assignInteger(GL_STENCIL_PASS_DEPTH_PASS, static_cast<GLint>(depthPass));
        ++state().stats.stateAssignments;
    }

    void APIENTRY glPolygonOffset(GLfloat factor, GLfloat units)
    {
        using namespace OpenMWPS3::Renderer;
        assignInteger(GL_POLYGON_OFFSET_FACTOR, static_cast<GLint>(factor * 256.f));
        assignInteger(GL_POLYGON_OFFSET_UNITS, static_cast<GLint>(units * 256.f));
        ++state().stats.stateAssignments;
    }

    void APIENTRY glPolygonMode(GLenum face, GLenum mode)
    {
        using namespace OpenMWPS3::Renderer;
        assignInteger(GL_POLYGON_MODE, static_cast<GLint>(face));
        assignInteger(GL_POLYGON_MODE + 1U, static_cast<GLint>(mode));
        ++state().stats.stateAssignments;
    }

    void APIENTRY glLineWidth(GLfloat width)
    {
        using namespace OpenMWPS3::Renderer;
        if (width <= 0.f)
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        assignInteger(GL_LINE_WIDTH, static_cast<GLint>(width * 256.f));
        ++state().stats.stateAssignments;
    }

    void APIENTRY glHint(GLenum target, GLenum mode)
    {
        OpenMWPS3::Renderer::assignInteger(target, static_cast<GLint>(mode));
        ++OpenMWPS3::Renderer::state().stats.stateAssignments;
    }

    void APIENTRY glBindTexture(GLenum target, GLuint texture)
    {
        using namespace OpenMWPS3::Renderer;
        GLuint* const binding = boundTexture(target);
        if (binding == nullptr || texture >= MaxTextures)
        {
            setError(binding == nullptr ? GL_INVALID_ENUM : GL_INVALID_VALUE);
            return;
        }
        if (texture != 0)
        {
            TextureState& entry = state().textures[texture];
            if (entry.alive && entry.target != 0 && entry.target != target)
            {
                setError(GL_INVALID_OPERATION);
                return;
            }
            entry.alive = true;
            entry.target = target;
        }
        *binding = texture;
        ++state().stats.stateAssignments;
    }

    void APIENTRY glGenTextures(GLsizei count, GLuint* textures)
    {
        using namespace OpenMWPS3::Renderer;
        if (count < 0 || (count > 0 && textures == nullptr))
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        BoundaryState& current = state();
        for (GLsizei index = 0; index < count; ++index)
        {
            while (current.nextTexture < MaxTextures
                && current.textures[current.nextTexture].alive)
                ++current.nextTexture;
            if (current.nextTexture >= MaxTextures)
            {
                setError(GL_OUT_OF_MEMORY);
                while (index < count)
                    textures[index++] = 0;
                return;
            }
            textures[index] = current.nextTexture;
            current.textures[current.nextTexture].alive = true;
            ++current.nextTexture;
        }
    }

    void APIENTRY glDeleteTextures(GLsizei count, const GLuint* textures)
    {
        using namespace OpenMWPS3::Renderer;
        if (count < 0 || (count > 0 && textures == nullptr))
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        BoundaryState& current = state();
        for (GLsizei index = 0; index < count; ++index)
        {
            const GLuint texture = textures[index];
            if (texture == 0 || texture >= MaxTextures)
                continue;
            current.textures[texture] = {};
            if (current.boundTexture1D == texture)
                current.boundTexture1D = 0;
            if (current.boundTexture2D == texture)
                current.boundTexture2D = 0;
            current.nextTexture = std::min(current.nextTexture, texture);
        }
    }

    void APIENTRY glTexParameteri(GLenum target, GLenum name, GLint value)
    {
        using namespace OpenMWPS3::Renderer;
        TextureState* const texture = currentTexture(target);
        if (texture == nullptr)
        {
            setError(GL_INVALID_OPERATION);
            return;
        }
        switch (name)
        {
            case GL_TEXTURE_WRAP_S: texture->wrapS = value; break;
            case GL_TEXTURE_WRAP_T: texture->wrapT = value; break;
            case GL_TEXTURE_MIN_FILTER: texture->minFilter = value; break;
            case GL_TEXTURE_MAG_FILTER: texture->magFilter = value; break;
            default: assignInteger(name, value); break;
        }
        ++state().stats.stateAssignments;
    }

    void APIENTRY glTexParameterf(GLenum target, GLenum name, GLfloat value)
    {
        glTexParameteri(target, name, static_cast<GLint>(value));
    }

    void APIENTRY glTexParameteriv(GLenum target, GLenum name, const GLint* value)
    {
        if (value == nullptr)
        {
            OpenMWPS3::Renderer::setError(GL_INVALID_VALUE);
            return;
        }
        glTexParameteri(target, name, *value);
    }

    void APIENTRY glTexParameterfv(GLenum target, GLenum name, const GLfloat* value)
    {
        if (value == nullptr)
        {
            OpenMWPS3::Renderer::setError(GL_INVALID_VALUE);
            return;
        }
        glTexParameterf(target, name, *value);
    }

    void APIENTRY glTexImage1D(GLenum target, GLint level, GLint internalFormat,
        GLsizei width, GLint, GLenum, GLenum, const void*)
    {
        using namespace OpenMWPS3::Renderer;
        describeTexture(target, level, internalFormat, width, 1);
        reject(RejectTextureUpload, "glTexImage1D", "native_texture_lowering_required");
    }

    void APIENTRY glTexImage2D(GLenum target, GLint level, GLint internalFormat,
        GLsizei width, GLsizei height, GLint, GLenum, GLenum, const void*)
    {
        using namespace OpenMWPS3::Renderer;
        describeTexture(target, level, internalFormat, width, height);
        reject(RejectTextureUpload, "glTexImage2D", "native_texture_lowering_required");
    }

    void APIENTRY glTexSubImage2D(GLenum, GLint, GLint, GLint, GLsizei,
        GLsizei, GLenum, GLenum, const void*)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectTextureUpload,
            "glTexSubImage2D", "native_texture_lowering_required");
    }

    void APIENTRY glCopyTexImage1D(
        GLenum, GLint, GLenum, GLint, GLint, GLsizei, GLint)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectTextureCopy,
            "glCopyTexImage1D", "native_render_target_path_required");
    }

    void APIENTRY glCopyTexImage2D(
        GLenum, GLint, GLenum, GLint, GLint, GLsizei, GLsizei, GLint)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectTextureCopy,
            "glCopyTexImage2D", "native_render_target_path_required");
    }

    void APIENTRY glCopyTexSubImage1D(
        GLenum, GLint, GLint, GLint, GLint, GLsizei)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectTextureCopy,
            "glCopyTexSubImage1D", "native_render_target_path_required");
    }

    void APIENTRY glCopyTexSubImage2D(
        GLenum, GLint, GLint, GLint, GLint, GLint, GLsizei, GLsizei)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectTextureCopy,
            "glCopyTexSubImage2D", "native_render_target_path_required");
    }

    void APIENTRY glDrawArrays(GLenum, GLint, GLsizei)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectDrawArrays,
            "glDrawArrays", "native_draw_packet_required");
    }

    void APIENTRY glDrawElements(GLenum, GLsizei, GLenum, const void*)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectDrawElements,
            "glDrawElements", "native_draw_packet_required");
    }

    void APIENTRY glReadPixels(
        GLint, GLint, GLsizei, GLsizei, GLenum, GLenum, void*)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectReadPixels,
            "glReadPixels", "native_readback_path_required");
    }

    void APIENTRY glGetTexImage(GLenum, GLint, GLenum, GLenum, void*)
    {
        OpenMWPS3::Renderer::reject(OpenMWPS3::Renderer::RejectGetTextureImage,
            "glGetTexImage", "native_readback_path_required");
    }

    void APIENTRY glGetTexLevelParameteriv(
        GLenum target, GLint level, GLenum name, GLint* output)
    {
        using namespace OpenMWPS3::Renderer;
        ++state().stats.queries;
        if (output == nullptr || level != 0)
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        const TextureState* const texture = currentTexture(target);
        if (texture == nullptr)
        {
            setError(GL_INVALID_OPERATION);
            *output = 0;
            return;
        }
        switch (name)
        {
            case GL_TEXTURE_WIDTH: *output = texture->width; break;
            case GL_TEXTURE_HEIGHT: *output = texture->height; break;
            case GL_TEXTURE_INTERNAL_FORMAT: *output = texture->internalFormat; break;
            default: *output = 0; setError(GL_INVALID_ENUM); break;
        }
    }

    void APIENTRY glGetTexParameteriv(GLenum target, GLenum name, GLint* output)
    {
        using namespace OpenMWPS3::Renderer;
        ++state().stats.queries;
        if (output == nullptr)
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        const TextureState* const texture = currentTexture(target);
        if (texture == nullptr)
        {
            *output = 0;
            setError(GL_INVALID_OPERATION);
            return;
        }
        switch (name)
        {
            case GL_TEXTURE_WRAP_S: *output = texture->wrapS; break;
            case GL_TEXTURE_WRAP_T: *output = texture->wrapT; break;
            case GL_TEXTURE_MIN_FILTER: *output = texture->minFilter; break;
            case GL_TEXTURE_MAG_FILTER: *output = texture->magFilter; break;
            default: *output = 0; setError(GL_INVALID_ENUM); break;
        }
    }

    void APIENTRY glGetBooleanv(GLenum name, GLboolean* output)
    {
        using namespace OpenMWPS3::Renderer;
        ++state().stats.queries;
        if (output == nullptr)
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        if (name == GL_COLOR_WRITEMASK)
        {
            std::copy(state().colorMask.begin(), state().colorMask.end(), output);
            return;
        }
        if (name == GL_DEPTH_WRITEMASK)
        {
            *output = state().depthMask;
            return;
        }
        GLboolean* const value = capability(name);
        if (value == nullptr)
        {
            *output = GL_FALSE;
            setError(GL_INVALID_ENUM);
            return;
        }
        *output = *value;
    }

    void APIENTRY glGetIntegerv(GLenum name, GLint* output)
    {
        using namespace OpenMWPS3::Renderer;
        ++state().stats.queries;
        if (output == nullptr)
        {
            setError(GL_INVALID_VALUE);
            return;
        }
        switch (name)
        {
            case GL_VIEWPORT:
                std::copy(state().viewport.begin(), state().viewport.end(), output);
                return;
            case GL_SCISSOR_BOX:
                std::copy(state().scissor.begin(), state().scissor.end(), output);
                return;
            case GL_MAJOR_VERSION: *output = 2; return;
            case GL_MINOR_VERSION: *output = 1; return;
            case GL_MAX_TEXTURE_SIZE: *output = 4096; return;
            case MaxTexture3DSize: *output = 0; return;
            case MaxArrayTextureLayers: *output = 0; return;
#ifdef GL_MAX_TEXTURE_COORDS
            case GL_MAX_TEXTURE_COORDS: *output = 16; return;
#endif
#ifdef GL_NUM_EXTENSIONS
            case GL_NUM_EXTENSIONS: *output = 0; return;
#endif
#ifdef GL_CURRENT_PROGRAM
            case GL_CURRENT_PROGRAM: *output = 0; return;
#endif
#ifdef GL_MAX_TEXTURE_UNITS
            case GL_MAX_TEXTURE_UNITS: *output = 16; return;
#endif
            case GL_MAX_TEXTURE_IMAGE_UNITS: *output = 16; return;
            case GL_MAX_COMBINED_TEXTURE_IMAGE_UNITS: *output = 16; return;
            case GL_TEXTURE_BINDING_1D:
                *output = static_cast<GLint>(state().boundTexture1D); return;
            case GL_TEXTURE_BINDING_2D:
                *output = static_cast<GLint>(state().boundTexture2D); return;
            case GL_DEPTH_FUNC: *output = static_cast<GLint>(state().depthFunction); return;
            case GL_CULL_FACE_MODE: *output = static_cast<GLint>(state().cullMode); return;
            case GL_FRONT_FACE: *output = static_cast<GLint>(state().frontWinding); return;
            case GL_DRAW_BUFFER: *output = static_cast<GLint>(state().drawBuffer); return;
            case GL_READ_BUFFER: *output = static_cast<GLint>(state().readBuffer); return;
            default:
                if (queryInteger(name, *output))
                    return;
                *output = 0;
                setError(GL_INVALID_ENUM);
                return;
        }
    }

    const GLubyte* APIENTRY glGetString(GLenum name)
    {
        using namespace OpenMWPS3::Renderer;
        ++state().stats.queries;
        switch (name)
        {
            case GL_VENDOR:
                return reinterpret_cast<const GLubyte*>("OpenMW PS3");
            case GL_RENDERER:
                return reinterpret_cast<const GLubyte*>("Native RSX packet backend");
            case GL_VERSION:
                return reinterpret_cast<const GLubyte*>("2.1 OpenMW PS3 boundary");
            case GL_SHADING_LANGUAGE_VERSION:
                return reinterpret_cast<const GLubyte*>("Finite Cg shader pack");
            case GL_EXTENSIONS:
                return reinterpret_cast<const GLubyte*>("");
            default:
                setError(GL_INVALID_ENUM);
                return nullptr;
        }
    }

    GLenum APIENTRY glGetError()
    {
        auto& current = OpenMWPS3::Renderer::state();
        ++current.stats.queries;
        const GLenum value = current.error;
        current.error = GL_NO_ERROR;
        return value;
    }

    void APIENTRY glFlush()
    {
        auto& current = OpenMWPS3::Renderer::state();
        if (current.sink != nullptr && current.sink->flush(false))
            ++current.stats.forwardedCommands;
    }

    void APIENTRY glFinish()
    {
        auto& current = OpenMWPS3::Renderer::state();
        if (current.sink != nullptr && current.sink->flush(true))
            ++current.stats.forwardedCommands;
    }
}
