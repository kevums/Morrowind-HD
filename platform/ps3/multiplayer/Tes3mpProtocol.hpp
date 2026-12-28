#pragma once

#include "Tes3mpConstants.hpp"
#include "Tes3mpEndpoint.hpp"

#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#include <BitStream.h>
#include <RakNetTypes.h>

namespace OpenMWPS3::Tes3mp
{
    struct Header
    {
        std::uint8_t messageId = 0;
        RakNet::RakNetGUID guid = RakNet::UNASSIGNED_CRABNET_GUID;
    };

    struct Handshake
    {
        Header header;
        std::string playerName;
        std::string serverPassword;
    };

    enum class GuiMessageType : std::int32_t
    {
        MessageBox = 0,
        CustomMessageBox = 1,
        InputDialog = 2,
        PasswordDialog = 3,
        ListBox = 4,
    };

    struct GuiMessage
    {
        Header header;
        std::int32_t id = 0;
        GuiMessageType type = GuiMessageType::MessageBox;
        std::string label;
        std::string data;
        std::string note;
        std::string buttons;
    };

    struct PreInit
    {
        Header header;
        std::vector<DataFileChecksum> dataFiles;
    };

    bool writeHeader(RakNet::BitStream& stream, std::uint8_t messageId,
        RakNet::RakNetGUID guid);
    bool readHeader(RakNet::BitStream& stream, Header& header);
    bool writePreInit(RakNet::BitStream& stream, RakNet::RakNetGUID guid,
        const std::vector<DataFileChecksum>& dataFiles);
    bool readPreInit(RakNet::BitStream& stream, PreInit& preInit);
    bool writeEmptyPreInit(RakNet::BitStream& stream, RakNet::RakNetGUID guid);
    bool readEmptyPreInit(RakNet::BitStream& stream, Header& header);
    bool writeHandshake(RakNet::BitStream& stream, RakNet::RakNetGUID guid,
        const std::string& playerName, const std::string& serverPassword);
    bool readHandshake(RakNet::BitStream& stream, Handshake& handshake);
    bool readGuiMessage(RakNet::BitStream& stream, GuiMessage& message);
    bool writeGuiResponse(RakNet::BitStream& stream,
        RakNet::RakNetGUID guid, const GuiMessage& message,
        std::string_view response);
    std::string makeAccountPasswordResponse(std::string_view password);
    bool writePlayerLoaded(
        RakNet::BitStream& stream, RakNet::RakNetGUID guid);
    bool readPlayerLoaded(RakNet::BitStream& stream, Header& header);
}
