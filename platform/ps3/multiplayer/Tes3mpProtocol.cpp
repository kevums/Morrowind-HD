#include "Tes3mpProtocol.hpp"

#include "../../common/hash/Sha256.hpp"

#include <algorithm>
#include <bit>
#include <utility>

#include <RakString.h>
#include <components/openmw-mp/NetworkMessages.hpp>

namespace OpenMWPS3::Tes3mp
{
    static_assert(ID_LOADED == 140,
        "TES3MP 0.8.1 loaded message ID drifted");
    static_assert(std::endian::native == std::endian::little
            || std::endian::native == std::endian::big,
        "TES3MP wire adaptation requires a conventional byte order");

    namespace
    {
        constexpr std::size_t MaximumGuiStringBytes = 64U * 1024U;

        void writeString(RakNet::BitStream& stream,
            const std::string_view value, const bool compressed)
        {
            const std::size_t bytes
                = std::min(value.size(), MaximumGuiStringBytes);
            RakNet::RakString text;
            text.AppendBytes(value.data(), bytes);
            if (compressed)
                RakNet::RakString::SerializeCompressed(
                    text.C_String(), &stream);
            else
                stream.Write(text);
        }

        bool readString(RakNet::BitStream& stream, std::string& value,
            const bool compressed)
        {
            RakNet::RakString text;
            const bool read = compressed
                ? text.DeserializeCompressed(&stream) : stream.Read(text);
            if (!read || text.GetLength() > MaximumGuiStringBytes)
                return false;
            value.assign(text.C_String(), text.GetLength());
            return true;
        }

        std::string sha256Hex(const std::string_view value)
        {
            const Hash::Sha256Hex digest = Hash::sha256LowerHex(value);
            return std::string(digest.data(), 64);
        }

        struct PreInitDataFileCounts
        {
            std::uint32_t hashCount = 0;
            std::uint32_t nameBytes = 0;
        };

        static_assert(sizeof(PreInitDataFileCounts) == 8,
            "TES3MP pre-init count pair must remain eight bytes");

        PreInitDataFileCounts adaptPreInitCountsEndian(
            const PreInitDataFileCounts& counts)
        {
            if constexpr (std::endian::native == std::endian::little)
                return counts;
            else
                return { counts.nameBytes, counts.hashCount };
        }
    }

    bool writeHeader(RakNet::BitStream& stream, const std::uint8_t messageId,
        const RakNet::RakNetGUID guid)
    {
        stream.Write(messageId);
        stream.Write(guid);
        return true;
    }

    bool readHeader(RakNet::BitStream& stream, Header& header)
    {
        return stream.Read(header.messageId) && stream.Read(header.guid);
    }

    bool writePreInit(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid,
        const std::vector<DataFileChecksum>& dataFiles)
    {
        if (dataFiles.empty() || dataFiles.size() > MaximumDataFiles)
            return false;
        writeHeader(stream, ID_GAME_PREINIT, guid);
        stream.Write(static_cast<std::uint32_t>(dataFiles.size()));
        for (const DataFileChecksum& dataFile : dataFiles)
        {
            if (dataFile.name.empty()
                || dataFile.name.size() > MaximumDataFileNameBytes)
                return false;
            const PreInitDataFileCounts counts = adaptPreInitCountsEndian(
                { 1, static_cast<std::uint32_t>(dataFile.name.size()) });
            stream.Write(counts);
        }
        for (const DataFileChecksum& dataFile : dataFiles)
        {
            RakNet::RakString name;
            name.AppendBytes(dataFile.name.data(), dataFile.name.size());
            stream.Write(name);
            stream.Write(dataFile.checksum);
        }
        return true;
    }

    bool readPreInit(RakNet::BitStream& stream, PreInit& preInit)
    {
        std::uint32_t count = 0;
        if (!readHeader(stream, preInit.header)
            || preInit.header.messageId != ID_GAME_PREINIT
            || !stream.Read(count) || count == 0
            || count > MaximumDataFiles)
            return false;
        std::vector<PreInitDataFileCounts> counts(count);
        for (PreInitDataFileCounts& item : counts)
        {
            PreInitDataFileCounts wire;
            if (!stream.Read(wire))
                return false;
            item = adaptPreInitCountsEndian(wire);
            if (item.hashCount != 1 || item.nameBytes == 0
                || item.nameBytes > MaximumDataFileNameBytes)
                return false;
        }
        preInit.dataFiles.clear();
        preInit.dataFiles.reserve(count);
        for (const PreInitDataFileCounts& item : counts)
        {
            RakNet::RakString name;
            DataFileChecksum dataFile;
            if (!stream.Read(name) || name.GetLength() != item.nameBytes
                || !stream.Read(dataFile.checksum))
                return false;
            dataFile.name.assign(name.C_String(), name.GetLength());
            preInit.dataFiles.push_back(std::move(dataFile));
        }
        return true;
    }

    bool writeEmptyPreInit(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid)
    {
        writeHeader(stream, ID_GAME_PREINIT, guid);
        stream.Write(std::uint32_t{0});
        return true;
    }

    bool readEmptyPreInit(RakNet::BitStream& stream, Header& header)
    {
        std::uint32_t pluginCount = 1;
        return readHeader(stream, header)
            && header.messageId == ID_GAME_PREINIT
            && stream.Read(pluginCount) && pluginCount == 0;
    }

    bool writeHandshake(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid, const std::string& playerName,
        const std::string& serverPassword)
    {
        writeHeader(stream, ID_SYSTEM_HANDSHAKE, guid);
        const std::string boundedName
            = playerName.substr(0, MaximumNameBytes);
        const std::string boundedPassword
            = serverPassword.substr(0, MaximumPasswordBytes);
        RakNet::RakString::SerializeCompressed(boundedName.c_str(), &stream);
        RakNet::RakString::SerializeCompressed(
            boundedPassword.c_str(), &stream);
        return true;
    }

    bool readHandshake(RakNet::BitStream& stream, Handshake& handshake)
    {
        RakNet::RakString playerName;
        RakNet::RakString serverPassword;
        if (!readHeader(stream, handshake.header)
            || handshake.header.messageId != ID_SYSTEM_HANDSHAKE
            || !playerName.DeserializeCompressed(&stream)
            || !serverPassword.DeserializeCompressed(&stream))
            return false;

        playerName.Truncate(
            std::min<std::size_t>(playerName.GetLength(), MaximumNameBytes));
        serverPassword.Truncate(std::min<std::size_t>(
            serverPassword.GetLength(), MaximumPasswordBytes));
        handshake.playerName = playerName.C_String();
        handshake.serverPassword = serverPassword.C_String();
        return true;
    }

    bool readGuiMessage(RakNet::BitStream& stream, GuiMessage& message)
    {
        std::int32_t type = 0;
        if (!readHeader(stream, message.header)
            || message.header.messageId != ID_GUI_MESSAGEBOX
            || !stream.Read(message.id) || !stream.Read(type)
            || type < static_cast<std::int32_t>(GuiMessageType::MessageBox)
            || type > static_cast<std::int32_t>(GuiMessageType::ListBox)
            || !readString(stream, message.label, false)
            || !readString(stream, message.data, true))
            return false;
        message.type = static_cast<GuiMessageType>(type);
        message.note.clear();
        message.buttons.clear();
        if (message.type == GuiMessageType::CustomMessageBox)
            return readString(stream, message.buttons, false);
        if (message.type == GuiMessageType::InputDialog
            || message.type == GuiMessageType::PasswordDialog)
            return readString(stream, message.note, false);
        return true;
    }

    bool writeGuiResponse(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid, const GuiMessage& message,
        const std::string_view response)
    {
        if (message.type != GuiMessageType::PasswordDialog)
            return false;
        writeHeader(stream, ID_GUI_MESSAGEBOX, guid);
        stream.Write(message.id);
        stream.Write(static_cast<std::int32_t>(message.type));
        writeString(stream, message.label, false);
        writeString(stream, response, true);
        writeString(stream, message.note, false);
        return true;
    }

    std::string makeAccountPasswordResponse(const std::string_view password)
    {
        if (password.empty() || password.size() > MaximumPasswordBytes)
            return {};
        const std::string first = sha256Hex(password);
        const std::string third = sha256Hex(sha256Hex(first));
        return sha256Hex(first + third);
    }

    bool writePlayerLoaded(
        RakNet::BitStream& stream, const RakNet::RakNetGUID guid)
    {
        return writeHeader(stream, ID_LOADED, guid);
    }

    bool readPlayerLoaded(RakNet::BitStream& stream, Header& header)
    {
        return readHeader(stream, header) && header.messageId == ID_LOADED;
    }
}
