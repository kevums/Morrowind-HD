#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

#include <components/resource/imagemanager.hpp>
#include <components/resource/resourcesystem.hpp>
#include <components/vfs/pathutil.hpp>
#include <osg/observer_ptr>

#include "apps/openmw/mwbase/environment.hpp"

namespace MorrowRead
{
    // OpenMW's ImageManager shares these images with the ordinary NIF material on
    // the held object. The native RSX texture cache versions entries by image
    // modified count; dirty() is needed even when the OSG texture pointer is stable.
    constexpr int Width = 256, Height = 512, LayoutWidth = 360;

    inline unsigned u16(const char* p)
    {
        return static_cast<unsigned char>(p[0]) | (static_cast<unsigned char>(p[1]) << 8);
    }

    inline unsigned u32(const char* p) { return u16(p) | (u16(p+2) << 16); }

    struct Leaf
    {
        osg::ref_ptr<osg::Image> image;
        std::vector<unsigned char> paper;
        std::vector<osg::observer_ptr<osg::Image>> priorImages;
        VFS::Path::NormalizedView path;
        int channels = 0;
        bool bgr = false;

        void open(VFS::Path::NormalizedView name)
        {
            image = MWBase::Environment::get().getResourceSystem()->getImageManager()->getImage(name);
            path=name; // Each caller uses a string literal for this material.
            auto fmt=image->getPixelFormat();
            channels = fmt == GL_RGB || fmt == GL_BGR ? 3 : fmt == GL_RGBA || fmt == GL_BGRA ? 4 : 0;
            bgr = fmt == GL_BGR || fmt == GL_BGRA;
            if (!channels || image->s()!=Width || image->t()!=Height || image->getDataType()!=GL_UNSIGNED_BYTE
                || !image->data() || image->getRowStepInBytes()!=Width*unsigned(channels))
                throw std::runtime_error("MorrowRead page material has an unsupported image format");
            paper.assign(image->data(),image->data()+Width*Height*channels);
        }

        // Camera/view changes on this port clear ImageManager's full cache.
        // The old actor can still own its inked image, while the replacement
        // actor receives a new, blank image from the same TGA. Keep the blank
        // paper snapshot from open() and transfer the current impression.
        bool followCache()
        {
            if (!image) return false;
            auto current=MWBase::Environment::get().getResourceSystem()->getImageManager()->getImage(path);
            if (current==image) return false;
            if (!current || !current->data() || current->s()!=Width || current->t()!=Height ||
                current->getPixelFormat()!=image->getPixelFormat() || current->getOrigin()!=image->getOrigin() ||
                current->getDataType()!=GL_UNSIGNED_BYTE || current->getRowStepInBytes()!=Width*unsigned(channels))
                return false;
            priorImages.erase(std::remove_if(priorImages.begin(),priorImages.end(),[&](const auto& w) {
                return !w.valid() || w.get()==current.get();
            }),priorImages.end());
            priorImages.emplace_back(image.get());
            std::memcpy(current->data(),image->data(),paper.size());
            current->dirty();
            image=std::move(current);
            return true;
        }

        void publish()
        {
            image->dirty();
            // Weak aliases do not hold an old player skeleton's images in RAM.
            // While old and new actors overlap, both exhibit the same print.
            for (auto it=priorImages.begin(); it!=priorImages.end();)
            {
                osg::ref_ptr<osg::Image> prior;
                if (it->lock(prior))
                {
                    std::memcpy(prior->data(),image->data(),paper.size());
                    prior->dirty();
                    ++it;
                }
                else it=priorImages.erase(it);
            }
        }

        void reset()
        {
            if (image && !paper.empty())
            {
                std::memcpy(image->data(),paper.data(),paper.size());
                publish();
            }
            *this=Leaf{};
        }

        void paint(std::string_view runs, std::string_view strike, int brightness)
        {
            if (!image || paper.empty()) return;
            followCache();
            unsigned char* dst=image->data();
            static constexpr unsigned levels[]{149,180,209,235,256};
            unsigned gain=levels[std::clamp(brightness,1,5)-1];
            if (gain==256) std::memcpy(dst,paper.data(),paper.size());
            else
                for (size_t i=0;i<paper.size();i+=channels)
                {
                    for (int c=0;c<3;++c) dst[i+c]=static_cast<unsigned char>(paper[i+c]*gain >> 8);
                    if (channels==4) dst[i+3]=paper[i+3];
                }
            const unsigned n=u16(strike.data()+4);
            const int em=u16(strike.data()+6);
            const auto* pixels=reinterpret_cast<const unsigned char*>(strike.data()+8+n*8);
            for (size_t i=0; i+8<=runs.size(); i+=8)
            {
                const char* cmd=runs.data()+i;
                const unsigned id=u16(cmd);
                const int size=static_cast<unsigned char>(cmd[6]);
                if (id>=n || size<5 || size>80) continue;
                const char* glyph=strike.data()+8+id*8;
                const int w=static_cast<unsigned char>(glyph[2]), h=static_cast<unsigned char>(glyph[3]);
                if (!w || !h) continue;
                const int gx=static_cast<signed char>(glyph[0]), gy=static_cast<signed char>(glyph[1]);
                const int x0=(int(u16(cmd+2))*em+gx*size)*Width/(em*LayoutWidth);
                const int y0=int(u16(cmd+4))+gy*size/em;
                const int width=std::max(1,(w*size*Width+em*LayoutWidth/2)/(em*LayoutWidth));
                const int height=std::max(1,(h*size+em/2)/em);
                const unsigned char* mask=pixels+u32(glyph+4);
                const bool accent=cmd[7]!=0;
                const unsigned ink[]{accent ? 103u : 42u,accent ? 43u : 29u,accent ? 26u : 19u};
                for (int y=std::max(0,-y0); y<height && y0+y<Height; ++y)
                {
                    const int row=image->getOrigin()==osg::Image::TOP_LEFT ? y0+y : Height-1-(y0+y);
                    unsigned char* line=dst+row*Width*channels;
                    // A small area filter keeps fine serifs intact when the physical
                    // folio is scaled down from the master glyph strike.
                    const int sy=(2*y+1)*h/(2*height);
                    const int sy2=std::min(h-1,(4*y+3)*h/(4*height));
                    for (int x=std::max(0,-x0); x<width && x0+x<Width; ++x)
                    {
                        const int sx=(4*x+1)*w/(4*width);
                        const int sx2=std::min(w-1,(4*x+3)*w/(4*width));
                        const unsigned a=(mask[sy*w+sx]+mask[sy*w+sx2]+mask[sy2*w+sx]+mask[sy2*w+sx2]+2)/4;
                        if (!a) continue;
                        unsigned char* p=line+(x0+x)*channels;
                        for (int c=0;c<3;++c)
                            p[c]=static_cast<unsigned char>((p[c]*(255-a)+ink[bgr ? 2-c : c]*a+127)/255);
                    }
                }
            }
            publish();
        }
    };

    struct Printer
    {
        std::string strike;
        Leaf leaves[2];
        Leaf turning;

        void close()
        {
            for (auto& leaf : leaves) leaf.reset();
            turning.reset();
            std::string{}.swap(strike);
        }

        void open(std::string_view data)
        {
            close();
            if (data.size()<8 || data.size()>1024*1024 || data.substr(0,4)!="MRI1") return;
            const size_t count=u16(data.data()+4), base=8+count*8;
            if (!count || count>3000 || base>data.size() || u16(data.data()+6)!=40) return;
            for (size_t i=0;i<count;++i)
            {
                const char* record=data.data()+8+i*8;
                size_t end=size_t(u32(record+4))+static_cast<unsigned char>(record[2])*static_cast<unsigned char>(record[3]);
                if (end>data.size()-base) return;
            }
            try
            {
                leaves[0].open(VFS::Path::NormalizedView("textures/morrowread/leaf_left.tga"));
                leaves[1].open(VFS::Path::NormalizedView("textures/morrowread/leaf_right.tga"));
                strike.assign(data);
            }
            catch (...)
            {
                close();
                throw;
            }
        }

        void paint(std::string_view left,std::string_view right,int light)
        {
            if (strike.empty()) return;
            leaves[0].paint(left,strike,light);
            leaves[1].paint(right,strike,light);
        }

        void printTurningLeaf(std::string_view runs,int light)
        {
            if (strike.empty()) return;
            if (!turning.image)
                turning.open(VFS::Path::NormalizedView("textures/morrowread/leaf_turn.tga"));
            turning.paint(runs,strike,light);
        }

        void syncAttachment()
        {
            if (strike.empty()) return;
            for (auto& leaf:leaves) leaf.followCache();
            turning.followCache();
        }
    };

    inline Printer printer;
}
