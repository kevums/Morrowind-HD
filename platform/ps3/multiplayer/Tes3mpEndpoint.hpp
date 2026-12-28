#pragma once

#include "Tes3mpConstants.hpp"

#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

namespace OpenMWPS3::Tes3mp
{
    struct DataFileChecksum
    {
        std::string name;
        std::uint32_t checksum = 0;
    };

    struct Endpoint
    {
        std::string host;
        std::uint16_t port = DefaultServerPort;
        std::string playerName = DefaultPlayerName;
        std::string serverPassword = DefaultServerPassword;
        std::string accountPassword;
        std::vector<DataFileChecksum> dataFiles;
    };

    enum class EndpointStatus : std::uint8_t
    {
        Ready = 0,
        FileNotFound,
        FileTooLarge,
        ReadFailed,
        MissingHost,
        InvalidHost,
        InvalidPort,
        InvalidPlayerName,
        InvalidServerPassword,
        InvalidAccountPassword,
        MissingDataFile,
        InvalidDataFile,
        DuplicateDataFile,
        TooManyDataFiles,
        DuplicateHost,
        DuplicatePort,
        DuplicatePlayerName,
        DuplicateServerPassword,
        DuplicateAccountPassword,
    };

    bool isValid(const Endpoint& endpoint) noexcept;
    EndpointStatus parseEndpointConfig(
        std::string_view text, Endpoint& endpoint,
        const std::vector<DataFileChecksum>* activeDataFiles = nullptr);
    EndpointStatus loadEndpointConfig(
        const char* path, Endpoint& endpoint,
        const std::vector<DataFileChecksum>* activeDataFiles = nullptr);
    const char* endpointStatusName(EndpointStatus status) noexcept;
}
