#include <NifFile.hpp>

#include <algorithm>
#include <cctype>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

namespace
{
    using Clock = std::chrono::steady_clock;

    struct Material
    {
        nifly::Vector3 ambient { 1.0F, 1.0F, 1.0F };
        nifly::Vector3 diffuse { 1.0F, 1.0F, 1.0F };
        nifly::Vector3 specular {};
        nifly::Color4 emissive {};
        float shininess = 0.0F;
        float alpha = 1.0F;
    };

    struct TransformNode
    {
        std::string name;
        std::string blockType;
        nifly::MatTransform transform;
        std::uint32_t blockId = 0;
    };

    struct ExportShape
    {
        std::string name;
        std::string blockType;
        std::string textureReference;
        std::string textureCandidate;
        std::string exclusionReason;
        Material material;
        std::vector<nifly::Vector3> vertices;
        std::vector<nifly::Vector3> normals;
        std::vector<nifly::Vector2> uvs;
        std::vector<nifly::Color4> colors;
        std::vector<nifly::Triangle> triangles;
        std::vector<TransformNode> ancestorChain;
        nifly::MatTransform localTransform;
        nifly::MatTransform globalTransform;
        std::uint32_t blockId = 0;
        std::size_t traversalOrdinal = 0;
        std::uint32_t flags = 0;
        bool collision = false;
        bool skinned = false;
        bool alphaTest = false;
        std::uint8_t alphaThreshold = 0;
        bool depthTest = true;
        bool depthWrite = true;
        std::uint32_t depthFunction = nifly::TEST_LESS_EQUAL;
        std::uint32_t textureApplyMode = 2;
        bool renderable = false;
    };

    [[nodiscard]] std::uint64_t microseconds(Clock::duration duration)
    {
        return static_cast<std::uint64_t>(
            std::chrono::duration_cast<std::chrono::microseconds>(duration).count());
    }

    void writeString(std::ostream& output, std::string_view value)
    {
        output << '"';
        for (const unsigned char character : value)
        {
            switch (character)
            {
                case '"': output << "\\\""; break;
                case '\\': output << "\\\\"; break;
                case '\b': output << "\\b"; break;
                case '\f': output << "\\f"; break;
                case '\n': output << "\\n"; break;
                case '\r': output << "\\r"; break;
                case '\t': output << "\\t"; break;
                default:
                    if (character < 0x20)
                    {
                        output << "\\u" << std::hex << std::setw(4) << std::setfill('0')
                               << static_cast<unsigned int>(character) << std::dec << std::setfill(' ');
                    }
                    else
                        output << character;
                    break;
            }
        }
        output << '"';
    }

    void writeFloat(std::ostream& output, float value)
    {
        if (!std::isfinite(value))
            throw std::runtime_error("NIF contains a non-finite floating-point value");
        output << std::setprecision(std::numeric_limits<float>::max_digits10) << value;
    }

    void writeVector2(std::ostream& output, const nifly::Vector2& value)
    {
        output << '[';
        writeFloat(output, value.u);
        output << ',';
        writeFloat(output, value.v);
        output << ']';
    }

    void writeVector3(std::ostream& output, const nifly::Vector3& value)
    {
        output << '[';
        writeFloat(output, value.x);
        output << ',';
        writeFloat(output, value.y);
        output << ',';
        writeFloat(output, value.z);
        output << ']';
    }

    void writeColor4(std::ostream& output, const nifly::Color4& value)
    {
        output << '[';
        writeFloat(output, value.r);
        output << ',';
        writeFloat(output, value.g);
        output << ',';
        writeFloat(output, value.b);
        output << ',';
        writeFloat(output, value.a);
        output << ']';
    }

    void writeTransform(std::ostream& output, const nifly::MatTransform& value)
    {
        output << "{\"translation\":";
        writeVector3(output, value.translation);
        output << ",\"rotation_rows\":[";
        writeVector3(output, value.rotation[0]);
        output << ',';
        writeVector3(output, value.rotation[1]);
        output << ',';
        writeVector3(output, value.rotation[2]);
        output << "],\"scale\":";
        writeFloat(output, value.scale);
        output << '}';
    }

    void writeTransformNode(std::ostream& output, const TransformNode& value)
    {
        output << "{\"block_id\":" << value.blockId << ",\"name\":";
        writeString(output, value.name);
        output << ",\"block_type\":";
        writeString(output, value.blockType);
        output << ",\"transform_to_parent\":";
        writeTransform(output, value.transform);
        output << '}';
    }

    template<typename T, typename Writer>
    void writeArray(std::ostream& output, const std::vector<T>& values, Writer writer)
    {
        output << '[';
        for (std::size_t index = 0; index < values.size(); ++index)
        {
            if (index != 0)
                output << ',';
            writer(output, values[index]);
        }
        output << ']';
    }

    [[nodiscard]] std::string textureCandidate(std::string reference)
    {
        std::replace(reference.begin(), reference.end(), '\\', '/');
        std::transform(reference.begin(), reference.end(), reference.begin(),
            [](unsigned char character) { return static_cast<char>(std::tolower(character)); });
        if (reference.rfind("textures/", 0) != 0)
            reference = "textures/" + reference;
        const auto extension = reference.find_last_of('.');
        if (extension == std::string::npos)
            reference += ".dds";
        else
            reference.replace(extension, std::string::npos, ".dds");
        return reference;
    }

    [[nodiscard]] nifly::MatTransform globalTransform(const nifly::NifFile& nif, nifly::NiShape* shape)
    {
        nifly::MatTransform result = shape->GetTransformToParent();
        for (auto* parent = nif.GetParentNode(shape); parent != nullptr; parent = nif.GetParentNode(parent))
            result = parent->GetTransformToParent().ComposeTransforms(result);
        return result;
    }

    [[nodiscard]] bool hasCollisionAncestor(const nifly::NifFile& nif, nifly::NiShape* shape)
    {
        for (auto* parent = nif.GetParentNode(shape); parent != nullptr; parent = nif.GetParentNode(parent))
        {
            const std::string_view type = parent->GetBlockName();
            if (type == "RootCollisionNode" || type == "NiCollisionSwitch")
                return true;
        }
        return false;
    }

    [[nodiscard]] std::vector<nifly::Vector3> calculateNormals(
        const std::vector<nifly::Vector3>& vertices, const std::vector<nifly::Triangle>& triangles)
    {
        std::vector<nifly::Vector3> normals(vertices.size());
        for (const auto& triangle : triangles)
        {
            nifly::Vector3 face = triangle.trinormal(vertices);
            normals[triangle.p1] += face;
            normals[triangle.p2] += face;
            normals[triangle.p3] += face;
        }
        for (auto& normal : normals)
            normal.Normalize();
        return normals;
    }

    [[nodiscard]] ExportShape extractShape(
        nifly::NifFile& nif, nifly::NiShape* shape, std::size_t traversalOrdinal)
    {
        ExportShape result;
        result.name = shape->name.get();
        result.blockType = shape->GetBlockName();
        result.blockId = nif.GetBlockID(shape);
        result.traversalOrdinal = traversalOrdinal;
        result.localTransform = shape->GetTransformToParent();
        for (auto* parent = nif.GetParentNode(shape); parent != nullptr;
             parent = nif.GetParentNode(parent))
        {
            result.ancestorChain.push_back({ parent->name.get(), parent->GetBlockName(),
                parent->GetTransformToParent(), nif.GetBlockID(parent) });
        }
        std::reverse(result.ancestorChain.begin(), result.ancestorChain.end());
        result.globalTransform = globalTransform(nif, shape);
        result.flags = shape->flags;
        result.collision = hasCollisionAncestor(nif, shape);
        result.skinned = shape->IsSkinned();
        shape->GetTriangles(result.triangles);
        nif.GetVertsForShape(shape, result.vertices);
        nif.GetUvsForShape(shape, result.uvs);
        nif.GetColorsForShape(shape, result.colors);

        if (const auto* sourceNormals = nif.GetNormalsForShape(shape); sourceNormals != nullptr)
            result.normals = *sourceNormals;
        if (result.normals.size() != result.vertices.size() && !result.vertices.empty())
            result.normals = calculateNormals(result.vertices, result.triangles);
        if (result.uvs.size() != result.vertices.size())
            result.uvs.assign(result.vertices.size(), nifly::Vector2 {});
        if (result.colors.size() != result.vertices.size())
            result.colors.assign(result.vertices.size(), nifly::Color4 { 1.0F, 1.0F, 1.0F, 1.0F });

        for (const auto& triangle : result.triangles)
        {
            if (triangle.p1 >= result.vertices.size() || triangle.p2 >= result.vertices.size()
                || triangle.p3 >= result.vertices.size())
                throw std::runtime_error("NIF triangle index exceeds the shape vertex count");
        }

        for (auto& vertex : result.vertices)
            vertex = result.globalTransform.ApplyTransform(vertex);
        for (auto& normal : result.normals)
        {
            normal = result.globalTransform.ApplyTransformToDir(normal);
            normal.Normalize();
        }

        if (nif.GetTextureSlot(shape, result.textureReference, 0) != 0)
            result.textureCandidate = textureCandidate(result.textureReference);
        if (const auto* material = nif.GetMaterialProperty(shape); material != nullptr)
        {
            result.material.ambient = material->colorAmbient;
            result.material.diffuse = material->colorDiffuse;
            result.material.specular = material->GetSpecularColor();
            result.material.emissive = material->GetEmissiveColor();
            result.material.shininess = material->GetGlossiness();
            result.material.alpha = material->GetAlpha();
        }
        if (const auto* alpha = nif.GetAlphaProperty(shape); alpha != nullptr)
        {
            result.alphaTest = true;
            result.alphaThreshold = alpha->threshold;
        }
        if (const auto* texturing = nif.GetTexturingProperty(shape); texturing != nullptr)
            result.textureApplyMode = texturing->applyMode;
        for (const auto& propertyRef : shape->propertyRefs)
        {
            if (const auto* depth = nif.GetHeader().GetBlock<nifly::NiZBufferProperty>(propertyRef);
                depth != nullptr)
            {
                result.depthTest = (depth->flags & 1U) != 0;
                result.depthWrite = (depth->flags & 2U) != 0;
                result.depthFunction = static_cast<std::uint32_t>(depth->testFunction);
            }
        }

        if (result.collision)
            result.exclusionReason = "collision_ancestor";
        else if (result.skinned)
            result.exclusionReason = "skinned_geometry_not_in_wp130_gate";
        else if (result.vertices.empty() || result.triangles.empty())
            result.exclusionReason = "empty_geometry";
        else if (result.textureCandidate.empty())
            result.exclusionReason = "missing_diffuse_texture";
        else
            result.renderable = true;
        return result;
    }

    void writeShape(std::ostream& output, const ExportShape& shape)
    {
        output << '{';
        output << "\"name\":";
        writeString(output, shape.name);
        output << ",\"block_type\":";
        writeString(output, shape.blockType);
        output << ",\"block_id\":" << shape.blockId
               << ",\"traversal_ordinal\":" << shape.traversalOrdinal
               << ",\"local_transform\":";
        writeTransform(output, shape.localTransform);
        output << ",\"ancestor_chain_order\":\"root_to_parent\",\"ancestor_chain\":";
        writeArray(output, shape.ancestorChain, writeTransformNode);
        output << ",\"global_transform\":";
        writeTransform(output, shape.globalTransform);
        output << ",\"flags\":" << shape.flags
               << ",\"collision\":" << (shape.collision ? "true" : "false")
               << ",\"skinned\":" << (shape.skinned ? "true" : "false")
               << ",\"renderable\":" << (shape.renderable ? "true" : "false")
               << ",\"exclusion_reason\":";
        writeString(output, shape.exclusionReason);
        output << ",\"texture_reference\":";
        writeString(output, shape.textureReference);
        output << ",\"texture_candidate\":";
        writeString(output, shape.textureCandidate);
        output << ",\"alpha_test\":" << (shape.alphaTest ? "true" : "false")
               << ",\"alpha_threshold\":" << static_cast<unsigned int>(shape.alphaThreshold)
               << ",\"depth_test\":" << (shape.depthTest ? "true" : "false")
               << ",\"depth_write\":" << (shape.depthWrite ? "true" : "false")
               << ",\"depth_function\":" << shape.depthFunction
               << ",\"texture_apply_mode\":" << shape.textureApplyMode
               << ",\"material\":{";
        output << "\"ambient\":";
        writeVector3(output, shape.material.ambient);
        output << ",\"diffuse\":";
        writeVector3(output, shape.material.diffuse);
        output << ",\"specular\":";
        writeVector3(output, shape.material.specular);
        output << ",\"emissive\":";
        writeColor4(output, shape.material.emissive);
        output << ",\"shininess\":";
        writeFloat(output, shape.material.shininess);
        output << ",\"alpha\":";
        writeFloat(output, shape.material.alpha);
        output << '}';
        output << ",\"vertices\":";
        writeArray(output, shape.vertices, writeVector3);
        output << ",\"normals\":";
        writeArray(output, shape.normals, writeVector3);
        output << ",\"uvs\":";
        writeArray(output, shape.uvs, writeVector2);
        output << ",\"colors\":";
        writeArray(output, shape.colors, writeColor4);
        output << ",\"triangles\":";
        writeArray(output, shape.triangles,
            [](std::ostream& stream, const nifly::Triangle& triangle)
            {
                stream << '[' << triangle.p1 << ',' << triangle.p2 << ',' << triangle.p3 << ']';
            });
        output << '}';
    }

    int run(const std::filesystem::path& inputPath, const std::filesystem::path& outputPath)
    {
        const auto loadBegin = Clock::now();
        nifly::NifFile nif;
        const int loadResult = nif.Load(inputPath);
        const auto loadEnd = Clock::now();
        if (loadResult != 0)
            throw std::runtime_error("nifly rejected the input with code " + std::to_string(loadResult));
        if (!nif.GetHeader().GetVersion().IsMW())
            throw std::runtime_error("WP130 accepts only Morrowind-family NIF versions");

        const auto extractBegin = Clock::now();
        std::vector<ExportShape> shapes;
        // Preserve scene-graph traversal order. NIF block order is not draw
        // order, and Morrowind meshes can rely on an overlay being submitted
        // before its coplanar base geometry (the WP130 chair seat is one).
        std::vector<nifly::NiObject*> sceneTree;
        nif.GetTree(sceneTree);
        std::size_t traversalOrdinal = 0;
        for (auto* object : sceneTree)
        {
            if (auto* shape = dynamic_cast<nifly::NiShape*>(object); shape != nullptr)
                shapes.push_back(extractShape(nif, shape, traversalOrdinal++));
        }
        const auto extractEnd = Clock::now();

        std::size_t renderedShapes = 0;
        std::size_t excludedShapes = 0;
        std::size_t renderedVertices = 0;
        std::size_t renderedTriangles = 0;
        for (const auto& shape : shapes)
        {
            if (shape.renderable)
            {
                ++renderedShapes;
                renderedVertices += shape.vertices.size();
                renderedTriangles += shape.triangles.size();
            }
            else
                ++excludedShapes;
        }
        if (renderedShapes == 0)
            throw std::runtime_error("no static textured geometry survived the WP130 filter");

        std::ofstream output(outputPath, std::ios::binary | std::ios::trunc);
        if (!output)
            throw std::runtime_error("failed to open output file: " + outputPath.string());
        output << '{';
        output << "\"schema\":2,\"source_name\":";
        writeString(output, inputPath.filename().string());
        output << ",\"nif_version\":";
        writeString(output, nif.GetHeader().GetVersion().GetVersionInfo());
        output << ",\"timing\":{";
        output << "\"host_load_us\":" << microseconds(loadEnd - loadBegin)
               << ",\"host_extract_us\":" << microseconds(extractEnd - extractBegin) << '}';
        output << ",\"summary\":{";
        output << "\"source_shapes\":" << shapes.size()
               << ",\"rendered_shapes\":" << renderedShapes
               << ",\"excluded_shapes\":" << excludedShapes
               << ",\"rendered_vertices\":" << renderedVertices
               << ",\"rendered_triangles\":" << renderedTriangles << '}';
        output << ",\"shapes\":";
        writeArray(output, shapes, writeShape);
        output << "}\n";
        if (!output)
            throw std::runtime_error("failed while writing output file: " + outputPath.string());

        std::cout << "OPENMW_PS3_NIF_EXPORT source_shapes=" << shapes.size()
                  << " rendered_shapes=" << renderedShapes
                  << " excluded_shapes=" << excludedShapes
                  << " vertices=" << renderedVertices
                  << " triangles=" << renderedTriangles
                  << " load_us=" << microseconds(loadEnd - loadBegin)
                  << " extract_us=" << microseconds(extractEnd - extractBegin) << '\n';
        return 0;
    }
}

int main(int argc, char** argv)
{
    if (argc != 3)
    {
        std::cerr << "usage: openmw_ps3_nif_content_exporter INPUT.nif OUTPUT.json\n";
        return 2;
    }
    try
    {
        return run(argv[1], argv[2]);
    }
    catch (const std::exception& error)
    {
        std::cerr << "openmw_ps3_nif_content_exporter: " << error.what() << '\n';
        return 1;
    }
}
