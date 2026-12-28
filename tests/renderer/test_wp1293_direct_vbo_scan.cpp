#include <osg/Geometry>
#include <osg/BufferObject>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <stdexcept>
#include <string>

namespace
{
    bool countAllocations = false;
    std::size_t allocations = 0;
}

void* operator new(std::size_t bytes)
{
    if (countAllocations) ++allocations;
    if (void* p = std::malloc(bytes ? bytes : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
void* operator new[](std::size_t bytes) { return ::operator new(bytes); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }

namespace
{
    void require(bool condition, const char* message)
    {
        if (!condition) throw std::runtime_error(message);
    }

    struct Fixture : osg::Geometry
    {
        void fill(const std::array<osg::ref_ptr<osg::Array>, 11>& slots)
        {
            _vertexArray = slots[0];
            _normalArray = slots[1];
            _colorArray = slots[2];
            _secondaryColorArray = slots[3];
            _fogCoordArray = slots[4];
            _texCoordList.assign(19, nullptr);
            _texCoordList[0] = slots[5];
            _texCoordList[3] = slots[6];
            _texCoordList[18] = slots[7];
            _vertexAttribList.assign(24, nullptr);
            _vertexAttribList[0] = slots[8];
            _vertexAttribList[7] = slots[9];
            _vertexAttribList[23] = slots[10];
        }
    };

    osg::VertexBufferObject* reference(const osg::Geometry& geometry)
    {
        osg::Geometry::ArrayList arrays;
        geometry.getArrayList(arrays);
        for (const auto& array : arrays)
            if (array->getVertexBufferObject()) return array->getVertexBufferObject();
        return nullptr;
    }

    unsigned int next(unsigned int& state)
    {
        state = state * 1664525u + 1013904223u;
        return state;
    }
}

int main(int argc, char** argv)
{
    try
    {
        const bool expectDirect = argc == 2 && std::string(argv[1]) == "direct";
        unsigned int state = 1293;
        std::size_t cases = 0;
        for (unsigned int test = 0; test != 4096; ++test)
        {
            osg::ref_ptr<Fixture> geometry = new Fixture;
            std::array<osg::ref_ptr<osg::Array>, 11> slots;
            osg::ref_ptr<osg::VertexBufferObject> shared = new osg::VertexBufferObject;
            for (auto& array : slots)
            {
                const unsigned int choice = next(state) >> 29;
                if (choice == 0) continue;
                array = new osg::Vec3Array;
                // Existing VBO lookup does not filter by binding or data size.
                array->setBinding(choice & 1 ? osg::Array::BIND_OVERALL : osg::Array::BIND_PER_VERTEX);
                if (choice >= 4) array->setVertexBufferObject(shared);
                else if (choice >= 2) array->setVertexBufferObject(new osg::VertexBufferObject);
            }
            geometry->fill(slots);
            osg::VertexBufferObject* expected = reference(*geometry);
            std::array<int, 11> counts;
            for (std::size_t i = 0; i != slots.size(); ++i)
                counts[i] = slots[i] ? slots[i]->referenceCount() : 0;
            osg::ref_ptr<osg::VertexBufferObject> result = geometry->getOrCreateVertexBufferObject();
            require(result.valid(), "lookup returned null");
            if (expected) require(result == expected, "first existing VBO changed");
            else
            {
                osg::ref_ptr<osg::VertexBufferObject> second = geometry->getOrCreateVertexBufferObject();
                require(second != result, "lookup unexpectedly cached an unattached VBO");
            }
            for (std::size_t i = 0; i != slots.size(); ++i)
                require(!slots[i] || slots[i]->referenceCount() == counts[i], "array ownership changed");
            ++cases;
        }
        // Empty geometry and each isolated fixed/list slot, including sparse tails.
        for (int slot = -1; slot != 11; ++slot)
        {
            osg::ref_ptr<Fixture> geometry = new Fixture;
            std::array<osg::ref_ptr<osg::Array>, 11> slots;
            osg::ref_ptr<osg::VertexBufferObject> expected = new osg::VertexBufferObject;
            if (slot >= 0)
            {
                slots[slot] = new osg::Vec3Array;
                slots[slot]->setVertexBufferObject(expected);
            }
            geometry->fill(slots);
            osg::ref_ptr<osg::VertexBufferObject> result = geometry->getOrCreateVertexBufferObject();
            require(slot < 0 ? result != expected : result == expected, "sparse slot lookup failed");
            ++cases;
        }
        // Exercise real setters: later arrays must reuse the vertex VBO.
        osg::ref_ptr<osg::Geometry> geometry = new osg::Geometry;
        osg::ref_ptr<osg::Vec3Array> vertices = new osg::Vec3Array(4);
        osg::ref_ptr<osg::Vec3Array> normals = new osg::Vec3Array(4);
        osg::ref_ptr<osg::Vec4Array> colors = new osg::Vec4Array(4);
        osg::ref_ptr<osg::Vec2Array> uv = new osg::Vec2Array(4);
        geometry->setVertexArray(vertices);
        geometry->setNormalArray(normals, osg::Array::BIND_PER_VERTEX);
        geometry->setColorArray(colors, osg::Array::BIND_PER_VERTEX);
        geometry->setTexCoordArray(3, uv, osg::Array::BIND_PER_VERTEX);
        auto* expected = vertices->getVertexBufferObject();
        require(expected && normals->getVertexBufferObject() == expected
            && colors->getVertexBufferObject() == expected && uv->getVertexBufferObject() == expected,
            "setter VBO sharing changed");
        constexpr std::size_t iterations = 100000;
        allocations = 0;
        const auto begin = std::chrono::steady_clock::now();
        countAllocations = true;
        bool same = true;
        for (std::size_t i = 0; i != iterations; ++i)
            same = same && geometry->getOrCreateVertexBufferObject() == expected;
        countAllocations = false;
        const auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now() - begin).count();
        require(same, "repeated lookup changed VBO");
        require(expectDirect ? allocations == 0 : allocations > 0, "allocation mechanism differs from expected path");
        std::printf("{\"cases\":%zu,\"iterations\":%zu,\"lookup_allocations\":%zu,"
                    "\"lookup_ns\":%lld,\"direct\":%s,\"passed\":true}\n",
                    cases + 1, iterations, allocations, static_cast<long long>(ns), expectDirect ? "true" : "false");
        return 0;
    }
    catch (const std::exception& error)
    {
        countAllocations = false;
        std::fprintf(stderr, "WP1293 test failed: %s\n", error.what());
        return 1;
    }
}
