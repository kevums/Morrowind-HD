#pragma once

#include <osg/Image>
#include <osg/observer_ptr>

namespace OpenMWPS3::OSG
{
    // Async PNG encoding owns a deep copy. Reuse its result only while that
    // copy still represents the authoritative overlay generation and pixels.
    class GlobalMapImageRevision
    {
    public:
        explicit GlobalMapImageRevision(const osg::Image* image = nullptr)
            : mImage(image), mModified(image ? image->getModifiedCount() : 0) {}
        bool matches(const osg::Image* image) const
        {
            osg::ref_ptr<const osg::Image> source;
            return image && mImage.lock(source) && source.get() == image && image->getModifiedCount() == mModified;
        }
    private:
        osg::observer_ptr<const osg::Image> mImage;
        unsigned mModified;
    };
}
