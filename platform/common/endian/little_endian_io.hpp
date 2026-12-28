#ifndef OPENMW_PS3_PLATFORM_COMMON_ENDIAN_LITTLE_ENDIAN_IO_HPP
#define OPENMW_PS3_PLATFORM_COMMON_ENDIAN_LITTLE_ENDIAN_IO_HPP

#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <type_traits>

namespace OpenMWPS3::Endian
{
    enum class HostOrder : std::uint8_t
    {
        little = 1,
        big = 2,
    };

    static_assert(std::endian::native == std::endian::little || std::endian::native == std::endian::big,
        "Mixed-endian hosts are unsupported");
    inline constexpr HostOrder NativeHostOrder
        = std::endian::native == std::endian::little ? HostOrder::little : HostOrder::big;

    namespace Detail
    {
        template <class UInt>
        constexpr UInt byteSwap(UInt value) noexcept
        {
            static_assert(std::is_unsigned_v<UInt>);
            UInt result = 0;
            for (std::size_t i = 0; i < sizeof(UInt); ++i)
            {
                result <<= 8;
                result |= value & static_cast<UInt>(0xff);
                value >>= 8;
            }
            return result;
        }

        template <HostOrder Order, class UInt>
        UInt loadNative(std::span<const std::byte, sizeof(UInt)> bytes) noexcept
        {
            static_assert(std::is_unsigned_v<UInt>);
            UInt result = 0;
            if constexpr (Order == HostOrder::little)
            {
                for (std::size_t i = 0; i < sizeof(UInt); ++i)
                    result |= static_cast<UInt>(std::to_integer<unsigned int>(bytes[i])) << (i * 8);
            }
            else
            {
                for (const std::byte value : bytes)
                {
                    result <<= 8;
                    result |= static_cast<UInt>(std::to_integer<unsigned int>(value));
                }
            }
            return result;
        }

        template <HostOrder Order, class UInt>
        void storeNative(UInt value, std::span<std::byte, sizeof(UInt)> bytes) noexcept
        {
            static_assert(std::is_unsigned_v<UInt>);
            if constexpr (Order == HostOrder::little)
            {
                for (std::size_t i = 0; i < sizeof(UInt); ++i)
                {
                    bytes[i] = static_cast<std::byte>(value & static_cast<UInt>(0xff));
                    value >>= 8;
                }
            }
            else
            {
                for (std::size_t i = sizeof(UInt); i > 0; --i)
                {
                    bytes[i - 1] = static_cast<std::byte>(value & static_cast<UInt>(0xff));
                    value >>= 8;
                }
            }
        }

        template <HostOrder Order, class UInt>
        constexpr UInt fromLittleEndian(UInt value) noexcept
        {
            if constexpr (Order == HostOrder::big)
                return byteSwap(value);
            return value;
        }

        template <HostOrder Order, class UInt>
        constexpr UInt toLittleEndian(UInt value) noexcept
        {
            if constexpr (Order == HostOrder::big)
                return byteSwap(value);
            return value;
        }
    }

    template <HostOrder SimulatedHostOrder>
    class BasicLittleEndianReader
    {
    public:
        explicit BasicLittleEndianReader(std::span<const std::byte> source) noexcept
            : mSource(source)
        {
        }

        std::size_t offset() const noexcept { return mOffset; }
        std::size_t remaining() const noexcept { return mSource.size() - mOffset; }

        std::uint8_t readU8() { return readUnsigned<std::uint8_t>(); }
        std::int8_t readI8() { return std::bit_cast<std::int8_t>(readUnsigned<std::uint8_t>()); }
        std::uint16_t readU16() { return readUnsigned<std::uint16_t>(); }
        std::int16_t readI16() { return std::bit_cast<std::int16_t>(readUnsigned<std::uint16_t>()); }
        std::uint32_t readU32() { return readUnsigned<std::uint32_t>(); }
        std::int32_t readI32() { return std::bit_cast<std::int32_t>(readUnsigned<std::uint32_t>()); }
        std::uint64_t readU64() { return readUnsigned<std::uint64_t>(); }
        std::int64_t readI64() { return std::bit_cast<std::int64_t>(readUnsigned<std::uint64_t>()); }
        float readF32() { return std::bit_cast<float>(readUnsigned<std::uint32_t>()); }
        double readF64() { return std::bit_cast<double>(readUnsigned<std::uint64_t>()); }
        std::uint16_t readFloat16Bits() { return readU16(); }
        std::uint16_t readIndex16() { return readU16(); }
        std::uint32_t readIndex32() { return readU32(); }

        std::array<std::uint8_t, 4> readRgba8()
        {
            return { readU8(), readU8(), readU8(), readU8() };
        }

        template <std::size_t Size>
        std::array<std::byte, Size> readBytes()
        {
            require(Size);
            std::array<std::byte, Size> result {};
            for (std::size_t i = 0; i < Size; ++i)
                result[i] = mSource[mOffset + i];
            mOffset += Size;
            return result;
        }

    private:
        std::span<const std::byte> mSource;
        std::size_t mOffset = 0;

        void require(std::size_t size) const
        {
            if (size > remaining())
                throw std::out_of_range("LittleEndianReader: truncated input");
        }

        template <class UInt>
        UInt readUnsigned()
        {
            static_assert(std::is_unsigned_v<UInt>);
            require(sizeof(UInt));
            const auto bytes = std::span<const std::byte, sizeof(UInt)>(mSource.data() + mOffset, sizeof(UInt));
            mOffset += sizeof(UInt);
            const UInt native = Detail::loadNative<SimulatedHostOrder, UInt>(bytes);
            return Detail::fromLittleEndian<SimulatedHostOrder>(native);
        }
    };

    template <HostOrder SimulatedHostOrder>
    class BasicLittleEndianWriter
    {
    public:
        explicit BasicLittleEndianWriter(std::span<std::byte> destination) noexcept
            : mDestination(destination)
        {
        }

        std::size_t offset() const noexcept { return mOffset; }
        std::size_t remaining() const noexcept { return mDestination.size() - mOffset; }

        void writeU8(std::uint8_t value) { writeUnsigned(value); }
        void writeI8(std::int8_t value) { writeUnsigned(std::bit_cast<std::uint8_t>(value)); }
        void writeU16(std::uint16_t value) { writeUnsigned(value); }
        void writeI16(std::int16_t value) { writeUnsigned(std::bit_cast<std::uint16_t>(value)); }
        void writeU32(std::uint32_t value) { writeUnsigned(value); }
        void writeI32(std::int32_t value) { writeUnsigned(std::bit_cast<std::uint32_t>(value)); }
        void writeU64(std::uint64_t value) { writeUnsigned(value); }
        void writeI64(std::int64_t value) { writeUnsigned(std::bit_cast<std::uint64_t>(value)); }
        void writeF32(float value) { writeUnsigned(std::bit_cast<std::uint32_t>(value)); }
        void writeF64(double value) { writeUnsigned(std::bit_cast<std::uint64_t>(value)); }
        void writeFloat16Bits(std::uint16_t value) { writeU16(value); }
        void writeIndex16(std::uint16_t value) { writeU16(value); }
        void writeIndex32(std::uint32_t value) { writeU32(value); }

        void writeRgba8(const std::array<std::uint8_t, 4>& value)
        {
            for (const std::uint8_t channel : value)
                writeU8(channel);
        }

        template <std::size_t Size>
        void writeBytes(const std::array<std::byte, Size>& value)
        {
            require(Size);
            for (const std::byte byte : value)
                mDestination[mOffset++] = byte;
        }

    private:
        std::span<std::byte> mDestination;
        std::size_t mOffset = 0;

        void require(std::size_t size) const
        {
            if (size > remaining())
                throw std::out_of_range("LittleEndianWriter: destination exhausted");
        }

        template <class UInt>
        void writeUnsigned(UInt value)
        {
            static_assert(std::is_unsigned_v<UInt>);
            require(sizeof(UInt));
            const UInt little = Detail::toLittleEndian<SimulatedHostOrder>(value);
            auto bytes = std::span<std::byte, sizeof(UInt)>(mDestination.data() + mOffset, sizeof(UInt));
            Detail::storeNative<SimulatedHostOrder>(little, bytes);
            mOffset += sizeof(UInt);
        }
    };

    using LittleEndianReader = BasicLittleEndianReader<NativeHostOrder>;
    using LittleEndianWriter = BasicLittleEndianWriter<NativeHostOrder>;

    struct CacheHeader
    {
        static constexpr std::size_t EncodedSize = 44;

        std::array<std::byte, 4> magic {};
        std::uint16_t schemaVersion = 0;
        HostOrder writerHostOrder = NativeHostOrder;
        std::uint8_t reserved = 0;
        std::array<std::byte, 32> contentHash {};
        std::uint32_t converterVersion = 0;
    };

    template <HostOrder Order>
    void writeCacheHeader(BasicLittleEndianWriter<Order>& writer, const CacheHeader& header)
    {
        writer.writeBytes(header.magic);
        writer.writeU16(header.schemaVersion);
        writer.writeU8(static_cast<std::uint8_t>(header.writerHostOrder));
        writer.writeU8(header.reserved);
        writer.writeBytes(header.contentHash);
        writer.writeU32(header.converterVersion);
    }

    template <HostOrder Order>
    CacheHeader readCacheHeader(BasicLittleEndianReader<Order>& reader)
    {
        CacheHeader result;
        result.magic = reader.template readBytes<4>();
        result.schemaVersion = reader.readU16();
        const std::uint8_t marker = reader.readU8();
        if (marker != static_cast<std::uint8_t>(HostOrder::little)
            && marker != static_cast<std::uint8_t>(HostOrder::big))
            throw std::runtime_error("CacheHeader: invalid host-endian marker");
        result.writerHostOrder = static_cast<HostOrder>(marker);
        result.reserved = reader.readU8();
        result.contentHash = reader.template readBytes<32>();
        result.converterVersion = reader.readU32();
        return result;
    }
}

#endif
