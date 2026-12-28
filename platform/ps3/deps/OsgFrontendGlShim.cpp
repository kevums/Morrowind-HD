#include "OsgFrontendGlShim.hpp"

#include <osg/GL>

namespace
{
    std::uint32_t sGlCallCount = 0;

    void recordGlCall()
    {
        ++sGlCallCount;
    }
}

void openmwPs3ResetOsgFrontendGlCallCount()
{
    sGlCallCount = 0;
}

std::uint32_t openmwPs3OsgFrontendGlCallCount()
{
    return sGlCallCount;
}

extern "C"
{
    void APIENTRY glClear(GLbitfield) { recordGlCall(); }
    void APIENTRY glClearColor(GLfloat, GLfloat, GLfloat, GLfloat) { recordGlCall(); }
    void APIENTRY glClearDepth(GLdouble) { recordGlCall(); }
    void APIENTRY glClearStencil(GLint) { recordGlCall(); }
    void APIENTRY glColorMask(GLboolean, GLboolean, GLboolean, GLboolean)
    {
        recordGlCall();
    }
    void APIENTRY glDepthMask(GLboolean) { recordGlCall(); }
    void APIENTRY glDeleteTextures(GLsizei, const GLuint*) { recordGlCall(); }
    void APIENTRY glDisable(GLenum) { recordGlCall(); }
    void APIENTRY glDrawBuffer(GLenum) { recordGlCall(); }
    void APIENTRY glDrawArrays(GLenum, GLint, GLsizei) { recordGlCall(); }
    void APIENTRY glDrawElements(GLenum, GLsizei, GLenum, const void*) { recordGlCall(); }
    void APIENTRY glEnable(GLenum) { recordGlCall(); }
    void APIENTRY glFinish() { recordGlCall(); }
    void APIENTRY glFlush() { recordGlCall(); }
    void APIENTRY glGetBooleanv(GLenum, GLboolean* data)
    {
        recordGlCall();
        if (data != nullptr)
            *data = GL_FALSE;
    }
    GLenum APIENTRY glGetError()
    {
        recordGlCall();
        return GL_INVALID_OPERATION;
    }
    void APIENTRY glGetIntegerv(GLenum, GLint* data)
    {
        recordGlCall();
        if (data != nullptr)
            *data = 0;
    }
    const GLubyte* APIENTRY glGetString(GLenum)
    {
        recordGlCall();
        return nullptr;
    }
    void APIENTRY glBindTexture(GLenum, GLuint) { recordGlCall(); }
    void APIENTRY glBlendFunc(GLenum, GLenum) { recordGlCall(); }
    void APIENTRY glCopyTexImage1D(
        GLenum, GLint, GLenum, GLint, GLint, GLsizei, GLint)
    {
        recordGlCall();
    }
    void APIENTRY glCopyTexImage2D(
        GLenum, GLint, GLenum, GLint, GLint, GLsizei, GLsizei, GLint)
    {
        recordGlCall();
    }
    void APIENTRY glCopyTexSubImage1D(
        GLenum, GLint, GLint, GLint, GLint, GLsizei)
    {
        recordGlCall();
    }
    void APIENTRY glCopyTexSubImage2D(
        GLenum, GLint, GLint, GLint, GLint, GLint, GLsizei, GLsizei)
    {
        recordGlCall();
    }
    void APIENTRY glGenTextures(GLsizei count, GLuint* textures)
    {
        recordGlCall();
        if (textures != nullptr)
        {
            for (GLsizei index = 0; index < count; ++index)
                textures[index] = 0;
        }
    }
    void APIENTRY glGetTexImage(GLenum, GLint, GLenum, GLenum, void*)
    {
        recordGlCall();
    }
    void APIENTRY glGetTexLevelParameteriv(GLenum, GLint, GLenum, GLint* data)
    {
        recordGlCall();
        if (data != nullptr)
            *data = 0;
    }
    void APIENTRY glPixelStorei(GLenum, GLint) { recordGlCall(); }
    void APIENTRY glReadPixels(
        GLint, GLint, GLsizei, GLsizei, GLenum, GLenum, void*)
    {
        recordGlCall();
    }
    void APIENTRY glReadBuffer(GLenum) { recordGlCall(); }
    void APIENTRY glScissor(GLint, GLint, GLsizei, GLsizei) { recordGlCall(); }
    void APIENTRY glStencilMask(GLuint) { recordGlCall(); }
    void APIENTRY glTexImage1D(
        GLenum, GLint, GLint, GLsizei, GLint, GLenum, GLenum, const void*)
    {
        recordGlCall();
    }
    void APIENTRY glTexImage2D(GLenum, GLint, GLint, GLsizei, GLsizei, GLint,
        GLenum, GLenum, const void*)
    {
        recordGlCall();
    }
    void APIENTRY glTexSubImage2D(GLenum, GLint, GLint, GLint, GLsizei,
        GLsizei, GLenum, GLenum, const void*)
    {
        recordGlCall();
    }
    void APIENTRY glTexParameterf(GLenum, GLenum, GLfloat) { recordGlCall(); }
    void APIENTRY glTexParameterfv(GLenum, GLenum, const GLfloat*)
    {
        recordGlCall();
    }
    void APIENTRY glTexParameteri(GLenum, GLenum, GLint) { recordGlCall(); }
    void APIENTRY glTexParameteriv(GLenum, GLenum, const GLint*)
    {
        recordGlCall();
    }
    void APIENTRY glViewport(GLint, GLint, GLsizei, GLsizei) { recordGlCall(); }
}
