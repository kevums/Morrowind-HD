// Real PNG/OSG storage and extracted native restore bodies. The save-record
// reader, kernel query, publication queue and GUI environment are modeled.
#include "platform/ps3/osg/OsgGlobalMapPng.hpp"
#include <osg/NodeCallback>
#include <osg/Texture2D>
#include <osgDB/Registry>
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <sstream>
#include <stdexcept>
#include <vector>

USE_OSGPLUGIN(png)

namespace {
    bool countAllocations = false;
    unsigned allocations = 0;
    std::size_t largestAllocation = 0;
}
[[gnu::noinline]] void* operator new(std::size_t bytes)
{
    if (countAllocations) {
        ++allocations;
        largestAllocation = std::max(largestAllocation, bytes);
    }
    if (auto* result = std::malloc(bytes ? bytes : 1)) return result;
    throw std::bad_alloc();
}
[[gnu::noinline]] void operator delete(void* p) noexcept { std::free(p); }
[[gnu::noinline]] void operator delete(void* p, std::size_t) noexcept { std::free(p); }
[[gnu::noinline]] void* operator new[](std::size_t bytes) { return ::operator new(bytes); }
[[gnu::noinline]] void operator delete[](void* p) noexcept { std::free(p); }
[[gnu::noinline]] void operator delete[](void* p, std::size_t) noexcept { std::free(p); }
[[gnu::noinline]] void* operator new(std::size_t bytes, const std::nothrow_t&) noexcept
{ try { return ::operator new(bytes); } catch (...) { return nullptr; } }
[[gnu::noinline]] void operator delete(void* p, const std::nothrow_t&) noexcept { std::free(p); }

namespace ESM {
    constexpr std::uint32_t REC_GMAP = 42;
    struct ESMReader;
    struct Cell { std::string mName = "Visited location"; };
    struct GlobalMap {
        struct Bounds { int mMinX=-29, mMaxX=23, mMinY=-19, mMaxY=28; } mBounds;
        using CellId = std::pair<int,int>;
        std::vector<char> mImageData;
        std::vector<CellId> mMarkers {{-2,-9}};
        void load(ESMReader&);
    };
    struct ESMReader { GlobalMap map; };
    void GlobalMap::load(ESMReader& reader) { *this = reader.map; }
}
namespace MWBase {
    struct Store {
        ESM::Cell cell;
        template<class T> Store& get() { return *this; }
        const ESM::Cell* search(int, int) { return &cell; }
    };
    struct Environment {
        Store store;
        static Environment& get() { static Environment value; return value; }
        Store* getESMStore() { return &store; }
    };
}
namespace Files {
    struct IMemStream : std::istringstream {
        IMemStream(const char* p, std::size_t n) : std::istringstream(std::string(p,n)) {}
    };
}
namespace Settings {
    struct Map { int mGlobalMapCellSize=18; };
    Map& map() { static Map value; return value; }
}
namespace Debug { enum Level { Error }; }
std::ostream& Log(Debug::Level) { return std::cerr; }
using s32 = int;
struct Ps3GlobalMapMemoryInfo { std::uint32_t total, available; };
std::uint32_t availableBytes = 8101888;
s32 queryPs3GlobalMapMemory(Ps3GlobalMapMemoryInfo* info)
{ info->available = availableBytes; return 0; }
#include WP1396_POLICY_BODY

struct Ps3GlobalMapUpdate : osg::NodeCallback {
    struct Queue { unsigned cancelled=0; void cancel() { ++cancelled; } } queue;
};
namespace MWRender {
    struct GlobalMap {
        osg::ref_ptr<osg::Image> mOverlayImage;
        osg::ref_ptr<osg::Texture2D> mOverlayTexture;
        osg::ref_ptr<osg::NodeCallback> mNativePublicationCallback;
        int mWidth=954, mHeight=864, mMinX=-29, mMaxX=23, mMinY=-19, mMaxY=28;
        unsigned fallbackCopies=0;
        GlobalMap() {
            mOverlayImage = new osg::Image;
            mOverlayImage->allocateImage(mWidth,mHeight,1,GL_RGBA,GL_UNSIGNED_BYTE,1);
            std::memset(mOverlayImage->data(),0,mOverlayImage->getTotalSizeInBytes());
            mOverlayTexture = new osg::Texture2D(mOverlayImage);
            mNativePublicationCallback = new Ps3GlobalMapUpdate;
        }
        void ensureLoaded() {}
        void read(ESM::GlobalMap&);
        void requestOverlayTextureUpdate(int x,int y,int w,int h,osg::ref_ptr<osg::Texture2D> source,
            bool clear,bool, float left=0, float top=0, float right=1, float bottom=1) {
            ++fallbackCopies;
            assert(OpenMWPS3::OSG::updateGlobalMapImage(*mOverlayImage,x,y,w,h,source->getImage(),
                nullptr,clear,left,top,right,bottom));
        }
    };
#include WP1396_READ_BODY
}
namespace MWGui {
    struct MapWindow {
        MWRender::GlobalMap* mGlobalMapRender;
        unsigned markers=0;
        void addVisitedLocation(const std::string&,int,int) { ++markers; }
        void readRecord(ESM::ESMReader&,std::uint32_t);
    };
#include WP1396_WINDOW_BODY
}

using OpenMWPS3::OSG::GlobalMapPngResult;
using OpenMWPS3::OSG::GlobalMapPngStats;
using OpenMWPS3::OSG::restoreGlobalMapPngInPlace;

std::vector<char> readFile(const char* path)
{
    std::ifstream stream(path,std::ios::binary);
    assert(stream);
    return {(std::istreambuf_iterator<char>(stream)),{}};
}

void appendPng(png_structp png,png_bytep data,png_size_t size)
{
    auto& bytes=*static_cast<std::vector<char>*>(png_get_io_ptr(png));
    bytes.insert(bytes.end(),data,data+size);
}
void flushPng(png_structp) {}

std::vector<char> encode(unsigned width,unsigned height,int color,int depth,bool interlace,
    std::vector<unsigned char> pixels,double gamma=0)
{
    std::vector<char> bytes;
    auto* png=png_create_write_struct(PNG_LIBPNG_VER_STRING,nullptr,nullptr,nullptr);
    auto* info=png_create_info_struct(png);
    assert(png && info);
    png_set_write_fn(png,&bytes,appendPng,flushPng);
    png_set_IHDR(png,info,width,height,depth,color,interlace?PNG_INTERLACE_ADAM7:PNG_INTERLACE_NONE,
        PNG_COMPRESSION_TYPE_DEFAULT,PNG_FILTER_TYPE_DEFAULT);
    png_color palette[4]={{11,29,67},{19,123,54},{200,0,239},{255,255,0}};
    png_byte alpha[4]={0,61,127,255};
    if(color==PNG_COLOR_TYPE_PALETTE) {
        png_set_PLTE(png,info,palette,4);
        png_set_tRNS(png,info,alpha,4,nullptr);
    }
    if(gamma) png_set_gAMA(png,info,gamma);
    png_write_info(png,info);
    assert(pixels.size()%height==0);
    std::vector<png_bytep> rows;
    for(unsigned y=0;y<height;++y) rows.push_back(pixels.data()+y*(pixels.size()/height));
    png_write_image(png,rows.data());
    png_write_end(png,nullptr);
    png_destroy_write_struct(&png,&info);
    return bytes;
}

osg::ref_ptr<osg::Image> image(unsigned width,unsigned height,unsigned char fill=0)
{
    osg::ref_ptr<osg::Image> result=new osg::Image;
    result->allocateImage(width,height,1,GL_RGBA,GL_UNSIGNED_BYTE,1);
    std::memset(result->data(),fill,result->getTotalSizeInBytes());
    return result;
}

void helperCases(const std::vector<char>& fixture,const std::vector<char>& expected)
{
    auto actual=image(954,864,37);
    const auto* identity=actual->data();
    const auto modified=actual->getModifiedCount();
    GlobalMapPngStats stats;
    allocations=0; largestAllocation=0; countAllocations=true;
    const auto result=restoreGlobalMapPngInPlace(fixture,*actual,&stats);
    countAllocations=false;
    assert(result==GlobalMapPngResult::Restored);
    assert(actual->data()==identity && actual->getModifiedCount()==modified+1);
    assert(expected.size()==actual->getTotalSizeInBytes());
    assert(std::memcmp(expected.data(),actual->data(),expected.size())==0);
    assert(stats.completedDecodes==2 && stats.interlacePasses==1);
    assert(allocations==1 && largestAllocation==stats.workspaceBytes);
    assert(stats.workspaceBytes<257*1024 && stats.arenaHighWater<=256*1024);

    unsigned formats=0;
    for(bool interlace : {false,true})
        for(int color : {PNG_COLOR_TYPE_RGBA,PNG_COLOR_TYPE_RGB,PNG_COLOR_TYPE_GRAY,
                         PNG_COLOR_TYPE_GRAY_ALPHA,PNG_COLOR_TYPE_PALETTE}) {
            constexpr unsigned w=13,h=9;
            const unsigned channels=color==PNG_COLOR_TYPE_RGBA?4:color==PNG_COLOR_TYPE_RGB?3:
                color==PNG_COLOR_TYPE_GRAY_ALPHA?2:1;
            std::vector<unsigned char> pixels(w*h*channels);
            for(unsigned n=0;n<pixels.size();++n)
                pixels[n]=color==PNG_COLOR_TYPE_PALETTE?n%4:static_cast<unsigned char>(n*37+17);
            const auto encoded=encode(w,h,color,8,interlace,pixels);
            auto dest=image(w,h,53);
            assert(restoreGlobalMapPngInPlace(encoded,*dest,&stats)==GlobalMapPngResult::Restored);
            assert(stats.interlacePasses==(interlace?7U:1U));
            const unsigned char palette[4][4]={{11,29,67,0},{19,123,54,61},{200,0,239,127},{255,255,0,255}};
            for(unsigned y=0;y<h;++y) for(unsigned x=0;x<w;++x) {
                const auto* p=pixels.data()+(y*w+x)*channels;
                const auto* d=dest->data(x,h-1-y);
                if(color==PNG_COLOR_TYPE_PALETTE) assert(std::memcmp(d,palette[*p],4)==0);
                else {
                    for(unsigned c=0;c<3;++c)
                        assert(d[c]==p[color==PNG_COLOR_TYPE_GRAY||color==PNG_COLOR_TYPE_GRAY_ALPHA?0:c]);
                    assert(d[3]==(color==PNG_COLOR_TYPE_RGBA?p[3]:color==PNG_COLOR_TYPE_GRAY_ALPHA?p[1]:255));
                }
            }
            ++formats;
        }
    // 16-bit PNG input is reduced to the authoritative 8-bit map storage.
    std::vector<unsigned char> sixteen(13*9*8);
    for(unsigned n=0;n<sixteen.size()/2;++n) sixteen[n*2]=sixteen[n*2+1]=static_cast<unsigned char>(n*13);
    const auto png16=encode(13,9,PNG_COLOR_TYPE_RGBA,16,true,sixteen);
    auto dest16=image(13,9);
    assert(restoreGlobalMapPngInPlace(png16,*dest16,&stats)==GlobalMapPngResult::Restored);
    for(unsigned y=0;y<9;++y) for(unsigned x=0;x<13;++x) for(unsigned c=0;c<4;++c)
        assert(dest16->data(x,8-y)[c]==sixteen[((y*13+x)*4+c)*2]);
    // Compare nondefault gAMA conversion with the original OSG PNG reader.
    std::vector<unsigned char> gammaPixels(13*9*4);
    for(unsigned n=0;n<gammaPixels.size();++n) gammaPixels[n]=static_cast<unsigned char>(n*19);
    const auto gammaPng=encode(13,9,PNG_COLOR_TYPE_RGBA,8,false,gammaPixels,1.0);
    auto gammaDest=image(13,9);
    assert(restoreGlobalMapPngInPlace(gammaPng,*gammaDest)==GlobalMapPngResult::Restored);
    auto* plugin=osgDB::Registry::instance()->getReaderWriterForExtension("png");
    std::istringstream stream(std::string(gammaPng.begin(),gammaPng.end()));
    auto reference=plugin->readImage(stream);
    assert(reference.success() && reference.getImage()->getTotalSizeInBytes()==gammaDest->getTotalSizeInBytes());
    assert(std::memcmp(reference.getImage()->data(),gammaDest->data(),gammaDest->getTotalSizeInBytes())==0);
    // Full-precision 16-bit gamma precedes normalization to the 8-bit overlay.
    // Include RGB without alpha to exercise 16-bit opaque filler handling.
    for(int color : {PNG_COLOR_TYPE_RGBA,PNG_COLOR_TYPE_RGB}) {
        const unsigned channels=color==PNG_COLOR_TYPE_RGBA?4:3;
        std::vector<unsigned char> input16(13*9*channels*2);
        for(unsigned n=0;n<input16.size();++n) input16[n]=static_cast<unsigned char>(n*29+11);
        const auto encoded=encode(13,9,color,16,true,input16,1.0);
        auto dest=image(13,9);
        assert(restoreGlobalMapPngInPlace(encoded,*dest)==GlobalMapPngResult::Restored);
        // The old plugin warns when reading Adam7, although its pixels decode.
        // Compare the new Adam7 output with the same noninterlaced reference.
        const auto referencePng=encode(13,9,color,16,false,input16,1.0);
        std::istringstream encodedStream(std::string(referencePng.begin(),referencePng.end()));
        auto old=plugin->readImage(encodedStream);
        assert(old.success() && old.getImage()->getDataType()==GL_UNSIGNED_SHORT);
        for(unsigned y=0;y<9;++y) for(unsigned x=0;x<13;++x) for(unsigned c=0;c<4;++c) {
            unsigned wanted=255;
            if(c<channels) {
                std::uint16_t sample;
                std::memcpy(&sample,old.getImage()->data(x,y)+c*2,2);
                wanted=(unsigned(sample)+128)/257;
            }
            assert(dest->data(x,y)[c]==wanted);
        }
    }

    unsigned rejected=0;
    const auto unchanged=[&](const std::vector<char>& bytes,GlobalMapPngResult want,std::size_t limit=256*1024) {
        std::memset(actual->data(),37,expected.size());
        const auto revision=actual->getModifiedCount();
        assert(restoreGlobalMapPngInPlace(bytes,*actual,nullptr,limit)==want);
        assert(actual->getModifiedCount()==revision);
        assert(std::all_of(actual->data(),actual->data()+expected.size(),[](unsigned char n){return n==37;}));
        ++rejected;
    };
    for(std::size_t size : {std::size_t(0),std::size_t(7),std::size_t(32),fixture.size()/2,fixture.size()-1})
        unchanged({fixture.begin(),fixture.begin()+size},GlobalMapPngResult::InvalidInput);
    for(std::size_t offset : {std::size_t(0),std::size_t(29),fixture.size()/2,fixture.size()-1}) {
        auto corrupt=fixture; corrupt[offset]^=1;
        unchanged(corrupt,GlobalMapPngResult::InvalidInput);
    }
    unchanged(fixture,GlobalMapPngResult::OutOfMemory,0);
    unchanged(fixture,GlobalMapPngResult::OutOfMemory,16384);
    unchanged(gammaPng,GlobalMapPngResult::DifferentSize);
    actual->setOrigin(osg::Image::TOP_LEFT);
    assert(restoreGlobalMapPngInPlace(fixture,*actual)==GlobalMapPngResult::InvalidDestination);
    actual->setOrigin(osg::Image::BOTTOM_LEFT);
    assert(restoreGlobalMapPngInPlace({reinterpret_cast<const char*>(actual->data()),64},*actual)
        ==GlobalMapPngResult::InvalidInput);
    std::cout<<"WP1396_PNG_HELPER_PASS formats="<<formats+4<<" rejected_unchanged="<<rejected
        <<" workspace_bytes="<<largestAllocation<<" cpp_allocations="<<allocations<<"\n";
}

int main(int argc,char** argv)
{
    assert(argc==4);
    const bool candidate=std::string(argv[1])=="candidate";
    assert(candidate || std::string(argv[1])=="control");
    const auto fixture=readFile(argv[2]), expected=readFile(argv[3]);
    assert(expected.size()==954*864*4);
    if(candidate) helperCases(fixture,expected);
    MWRender::GlobalMap map;
    MWGui::MapWindow window{&map};
    ESM::ESMReader reader;
    reader.map.mImageData=fixture;
    const auto* pointer=map.mOverlayImage->data();
    window.readRecord(reader,ESM::REC_GMAP);
    assert(window.markers==1 && map.mOverlayImage->data()==pointer);
    if(candidate) {
        assert(std::memcmp(map.mOverlayImage->data(),expected.data(),expected.size())==0);
        assert(map.fallbackCopies==0 && map.mOverlayTexture->getImage()==map.mOverlayImage.get());
        assert(!map.mOverlayTexture->getUnRefImageDataAfterApply());
        assert(static_cast<Ps3GlobalMapUpdate*>(map.mNativePublicationCallback.get())->queue.cancelled==1);
        // Changed bounds keep the legacy resampling path, but must reject a
        // low-memory load instead of proceeding with an erased map.
        reader.map.mBounds.mMinX-=1; reader.map.mBounds.mMaxX-=1;
        bool rejected=false;
        try { window.readRecord(reader,ESM::REC_GMAP); } catch(const std::runtime_error&) { rejected=true; }
        assert(rejected && map.fallbackCopies==0 && window.markers==1);
        assert(std::memcmp(map.mOverlayImage->data(),expected.data(),expected.size())==0);
        availableBytes=32*1024*1024;
        window.readRecord(reader,ESM::REC_GMAP);
        assert(map.fallbackCopies==1 && window.markers==2);
        reader.map.mBounds=ESM::GlobalMap::Bounds{};
        reader.map.mImageData.pop_back();
        rejected=false;
        try { window.readRecord(reader,ESM::REC_GMAP); } catch(const std::runtime_error&) { rejected=true; }
        assert(rejected && window.markers==2);
    } else {
        assert(map.fallbackCopies==0);
        assert(std::all_of(map.mOverlayImage->data(),map.mOverlayImage->data()+expected.size(),
            [](unsigned char n){return n==0;}));
        availableBytes=32*1024*1024;
        window.readRecord(reader,ESM::REC_GMAP);
        assert(map.fallbackCopies==1 && std::memcmp(map.mOverlayImage->data(),expected.data(),expected.size())==0);
    }
    std::cout<<"WP1396_MAP_RESTORE_BODY_PASS variant="<<argv[1]<<" observed_low_memory_map_loss="
        <<(candidate?0:1)<<" libpng="<<PNG_LIBPNG_VER_STRING<<"\n";
}
