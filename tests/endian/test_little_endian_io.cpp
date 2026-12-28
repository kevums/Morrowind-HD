#include <platform/common/endian/little_endian_io.hpp>

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace
{
    using OpenMWPS3::Endian::CacheHeader;
    using OpenMWPS3::Endian::HostOrder;

#if OPENMW_PS3_TEST_FORCED_BIG
    inline constexpr HostOrder TestHostOrder = HostOrder::big;
#else
    inline constexpr HostOrder TestHostOrder = OpenMWPS3::Endian::NativeHostOrder;
#endif

    using Reader = OpenMWPS3::Endian::BasicLittleEndianReader<TestHostOrder>;
    using Writer = OpenMWPS3::Endian::BasicLittleEndianWriter<TestHostOrder>;

    [[noreturn]] void fail(const std::string& message)
    {
        throw std::runtime_error(message);
    }

    void require(bool condition, const std::string& message)
    {
        if (!condition)
            fail(message);
    }

    unsigned int parseHexByte(const std::string& token)
    {
        if (token.empty() || token.size() > 2)
            fail("Invalid hex fixture token: " + token);
        unsigned int result = 0;
        for (const char value : token)
        {
            result <<= 4;
            if (value >= '0' && value <= '9')
                result |= static_cast<unsigned int>(value - '0');
            else if (value >= 'a' && value <= 'f')
                result |= static_cast<unsigned int>(value - 'a' + 10);
            else if (value >= 'A' && value <= 'F')
                result |= static_cast<unsigned int>(value - 'A' + 10);
            else
                fail("Invalid hex fixture token: " + token);
        }
        return result;
    }

    std::vector<std::byte> readHexFixture(const std::string& path)
    {
        std::ifstream input(path);
        if (!input)
            fail("Unable to open fixture: " + path);

        std::vector<std::byte> result;
        std::string line;
        while (std::getline(input, line))
        {
            if (const std::size_t comment = line.find('#'); comment != std::string::npos)
                line.erase(comment);
            std::istringstream tokens(line);
            std::string token;
            while (tokens >> token)
            {
                const unsigned int value = parseHexByte(token);
                result.push_back(static_cast<std::byte>(value));
            }
        }
        return result;
    }

    std::string hex(const std::array<std::byte, 32>& bytes)
    {
        std::ostringstream result;
        result << std::hex << std::setfill('0');
        for (const std::byte value : bytes)
            result << std::setw(2) << std::to_integer<unsigned int>(value);
        return result.str();
    }

    std::string magic(const std::array<std::byte, 4>& bytes)
    {
        std::string result;
        result.reserve(bytes.size());
        for (const std::byte value : bytes)
            result.push_back(static_cast<char>(std::to_integer<unsigned char>(value)));
        return result;
    }

    struct Values
    {
        std::uint8_t u8 = 0;
        std::int8_t i8 = 0;
        std::uint16_t u16 = 0;
        std::int16_t i16 = 0;
        std::uint32_t u32 = 0;
        std::int32_t i32 = 0;
        std::uint64_t u64 = 0;
        std::int64_t i64 = 0;
        float f32 = 0;
        double f64 = 0;
        std::uint16_t halfBits = 0;
        std::uint16_t index16 = 0;
        std::uint32_t index32 = 0;
        std::array<std::uint8_t, 4> rgba {};
        CacheHeader cacheHeader;
    };

    Values readValues(std::span<const std::byte> bytes)
    {
        Reader reader(bytes);
        Values result;
        result.u8 = reader.readU8();
        result.i8 = reader.readI8();
        result.u16 = reader.readU16();
        result.i16 = reader.readI16();
        result.u32 = reader.readU32();
        result.i32 = reader.readI32();
        result.u64 = reader.readU64();
        result.i64 = reader.readI64();
        result.f32 = reader.readF32();
        result.f64 = reader.readF64();
        result.halfBits = reader.readFloat16Bits();
        result.index16 = reader.readIndex16();
        result.index32 = reader.readIndex32();
        result.rgba = reader.readRgba8();
        result.cacheHeader = OpenMWPS3::Endian::readCacheHeader(reader);
        require(reader.remaining() == 0, "Reader did not consume the complete fixture");
        return result;
    }

    void verifyValues(const Values& value)
    {
        require(value.u8 == 0xab, "u8 mismatch");
        require(value.i8 == -2, "i8 mismatch");
        require(value.u16 == 0x1234, "u16 mismatch");
        require(value.i16 == -1234, "i16 mismatch");
        require(value.u32 == 0x89abcdefU, "u32 mismatch");
        require(value.i32 == -12345678, "i32 mismatch");
        require(value.u64 == 0x0123456789abcdefULL, "u64 mismatch");
        require(value.i64 == -0x0123456789abcdefLL, "i64 mismatch");
        require(value.f32 == 1.5F, "f32 mismatch");
        require(value.f64 == -2.25, "f64 mismatch");
        require(value.halfBits == 0x3c00, "float16 bits mismatch");
        require(value.index16 == 0x0201, "index16 mismatch");
        require(value.index32 == 0x01020304U, "index32 mismatch");
        require(value.rgba == std::array<std::uint8_t, 4> { 0x11, 0x22, 0x33, 0x44 }, "RGBA mismatch");
        require(magic(value.cacheHeader.magic) == "OMW3", "cache magic mismatch");
        require(value.cacheHeader.schemaVersion == 0x0102, "cache schema mismatch");
        require(value.cacheHeader.writerHostOrder == HostOrder::big, "cache endian marker mismatch");
        require(value.cacheHeader.reserved == 0, "cache reserved byte mismatch");
        require(value.cacheHeader.converterVersion == 0x00010002U, "cache converter version mismatch");
        for (std::size_t i = 0; i < value.cacheHeader.contentHash.size(); ++i)
            require(value.cacheHeader.contentHash[i] == static_cast<std::byte>(i), "cache content hash mismatch");
    }

    std::vector<std::byte> writeValues(const Values& value, std::size_t size)
    {
        std::vector<std::byte> result(size);
        Writer writer(result);
        writer.writeU8(value.u8);
        writer.writeI8(value.i8);
        writer.writeU16(value.u16);
        writer.writeI16(value.i16);
        writer.writeU32(value.u32);
        writer.writeI32(value.i32);
        writer.writeU64(value.u64);
        writer.writeI64(value.i64);
        writer.writeF32(value.f32);
        writer.writeF64(value.f64);
        writer.writeFloat16Bits(value.halfBits);
        writer.writeIndex16(value.index16);
        writer.writeIndex32(value.index32);
        writer.writeRgba8(value.rgba);
        OpenMWPS3::Endian::writeCacheHeader(writer, value.cacheHeader);
        require(writer.remaining() == 0, "Writer did not fill the complete fixture");
        return result;
    }

    void verifyBoundsAndMarkerChecks()
    {
        std::array<std::byte, 1> oneByte {};
        Reader reader(oneByte);
        try
        {
            static_cast<void>(reader.readU16());
            fail("Reader accepted truncated input");
        }
        catch (const std::out_of_range&)
        {
        }

        Writer writer(oneByte);
        try
        {
            writer.writeU16(1);
            fail("Writer accepted an undersized destination");
        }
        catch (const std::out_of_range&)
        {
        }

        std::array<std::byte, CacheHeader::EncodedSize> badHeader {};
        badHeader[6] = static_cast<std::byte>(0xff);
        Reader badReader(badHeader);
        try
        {
            static_cast<void>(OpenMWPS3::Endian::readCacheHeader(badReader));
            fail("Reader accepted an invalid host-endian marker");
        }
        catch (const std::runtime_error&)
        {
        }
    }

    void writeSemanticJson(const Values& value, const std::string& path)
    {
        std::ofstream output(path, std::ios::binary);
        if (!output)
            fail("Unable to create semantic output: " + path);
        output << "{\n"
               << "  \"schema\": 1,\n"
               << "  \"scalars\": {\n"
               << "    \"u8\": " << static_cast<unsigned int>(value.u8) << ",\n"
               << "    \"i8\": " << static_cast<int>(value.i8) << ",\n"
               << "    \"u16\": " << value.u16 << ",\n"
               << "    \"i16\": " << value.i16 << ",\n"
               << "    \"u32\": " << value.u32 << ",\n"
               << "    \"i32\": " << value.i32 << ",\n"
               << "    \"u64\": \"" << value.u64 << "\",\n"
               << "    \"i64\": \"" << value.i64 << "\",\n"
               << "    \"f32\": " << value.f32 << ",\n"
               << "    \"f64\": " << value.f64 << ",\n"
               << "    \"float16_bits\": " << value.halfBits << ",\n"
               << "    \"index16\": " << value.index16 << ",\n"
               << "    \"index32\": " << value.index32 << ",\n"
               << "    \"rgba8\": [17, 34, 51, 68]\n"
               << "  },\n"
               << "  \"cache_header\": {\n"
               << "    \"magic\": \"" << magic(value.cacheHeader.magic) << "\",\n"
               << "    \"schema_version\": " << value.cacheHeader.schemaVersion << ",\n"
               << "    \"writer_host_endian\": \"big\",\n"
               << "    \"content_hash\": \"" << hex(value.cacheHeader.contentHash) << "\",\n"
               << "    \"converter_version\": " << value.cacheHeader.converterVersion << "\n"
               << "  }\n"
               << "}\n";
    }
}

int main(int argc, char** argv)
{
    try
    {
        if (argc != 5 || std::string(argv[1]) != "--fixture-hex" || std::string(argv[3]) != "--emit-semantic")
        {
            std::cerr << "usage: endian-test --fixture-hex FILE --emit-semantic FILE\n";
            return 2;
        }

        const std::vector<std::byte> fixture = readHexFixture(argv[2]);
        require(fixture.size() == 98, "Fixture size must be 98 bytes");
        const Values values = readValues(fixture);
        verifyValues(values);
        require(writeValues(values, fixture.size()) == fixture, "Writer did not reproduce canonical little-endian bytes");
        verifyBoundsAndMarkerChecks();
        writeSemanticJson(values, argv[4]);
        std::cout << "PASS host_policy=" << (TestHostOrder == HostOrder::big ? "big" : "little")
                  << " bytes=" << fixture.size() << '\n';
        return 0;
    }
    catch (const std::exception& error)
    {
        std::cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
}
