#include <osg/GL>

extern "C"
{
    // WP-425/WP-430 extend the finite link surface without creating a
    // renderer. Route any accidental call through the WP-420 counter-bearing
    // shim.
    void APIENTRY glCullFace(GLenum) { glFlush(); }
    void APIENTRY glDepthFunc(GLenum) { glFlush(); }
    void APIENTRY glDepthRange(GLdouble, GLdouble) { glFlush(); }
    void APIENTRY glFrontFace(GLenum) { glFlush(); }
    void APIENTRY glHint(GLenum, GLenum) { glFlush(); }
    void APIENTRY glLineWidth(GLfloat) { glFlush(); }
    void APIENTRY glPolygonMode(GLenum, GLenum) { glFlush(); }
    void APIENTRY glPolygonOffset(GLfloat, GLfloat) { glFlush(); }
    void APIENTRY glStencilFunc(GLenum, GLint, GLuint) { glFlush(); }
    void APIENTRY glStencilOp(GLenum, GLenum, GLenum) { glFlush(); }
}
