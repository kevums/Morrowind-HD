#include "Tes3mpEndpoint.hpp"
#include "Tes3mpClientProfile.hpp"

#include <cctype>
#include <cstdio>
#include <limits>
#include <memory>
#include <new>
#include <utility>

namespace OpenMWPS3::Tes3mp
{
    namespace
    {
        std::string_view trim(std::string_view value)
        {
            while (!value.empty()
                && std::isspace(static_cast<unsigned char>(value.front())))
                value.remove_prefix(1);
            while (!value.empty()
                && std::isspace(static_cast<unsigned char>(value.back())))
                value.remove_suffix(1);
            return value;
        }

        bool validHost(std::string_view host)
        {
            if (host.empty() || host.size() > MaximumHostBytes)
                return false;
            for (const char character : host)
            {
                const unsigned char value
                    = static_cast<unsigned char>(character);
                if (std::isspace(value) || std::iscntrl(value))
                    return false;
            }
            return true;
        }

        bool parsePort(std::string_view text, std::uint16_t& port)
        {
            text = trim(text);
            if (text.empty())
                return false;
            std::uint32_t value = 0;
            for (const char character : text)
            {
                if (character < '0' || character > '9')
                    return false;
                value = value * 10U
                    + static_cast<std::uint32_t>(character - '0');
                if (value > std::numeric_limits<std::uint16_t>::max())
                    return false;
            }
            if (value == 0)
                return false;
            port = static_cast<std::uint16_t>(value);
            return true;
        }

        bool parseHexChecksum(
            std::string_view text, std::uint32_t& checksum)
        {
            text = trim(text);
            if (text.starts_with("0x") || text.starts_with("0X"))
                text.remove_prefix(2);
            if (text.empty() || text.size() > 8)
                return false;
            std::uint32_t value = 0;
            for (const char character : text)
            {
                unsigned digit = 0;
                if (character >= '0' && character <= '9')
                    digit = static_cast<unsigned>(character - '0');
                else if (character >= 'a' && character <= 'f')
                    digit = 10U + static_cast<unsigned>(character - 'a');
                else if (character >= 'A' && character <= 'F')
                    digit = 10U + static_cast<unsigned>(character - 'A');
                else
                    return false;
                value = (value << 4U) | digit;
            }
            checksum = value;
            return true;
        }

        EndpointStatus parseDataFile(
            std::string_view value, Endpoint& endpoint)
        {
            if (endpoint.dataFiles.size() >= MaximumDataFiles)
                return EndpointStatus::TooManyDataFiles;
            const std::size_t separator = value.rfind('|');
            if (separator == std::string_view::npos)
                return EndpointStatus::InvalidDataFile;
            const std::string_view name = trim(value.substr(0, separator));
            const std::string_view checksumText
                = trim(value.substr(separator + 1));
            if (name.empty() || name.size() > MaximumDataFileNameBytes)
                return EndpointStatus::InvalidDataFile;
            for (const DataFileChecksum& dataFile : endpoint.dataFiles)
            {
                if (dataFile.name == name)
                    return EndpointStatus::DuplicateDataFile;
            }
            DataFileChecksum dataFile;
            dataFile.name.assign(name.data(), name.size());
            if (!parseHexChecksum(checksumText, dataFile.checksum))
                return EndpointStatus::InvalidDataFile;
            endpoint.dataFiles.push_back(std::move(dataFile));
            return EndpointStatus::Ready;
        }
    }

    bool isValid(const Endpoint& endpoint) noexcept
    {
        if (!validHost(endpoint.host) || endpoint.port == 0
            || endpoint.playerName.empty()
            || endpoint.playerName.size() > MaximumNameBytes
            || endpoint.serverPassword.size() > MaximumPasswordBytes
            || endpoint.accountPassword.size() > MaximumPasswordBytes
            || endpoint.dataFiles.empty()
            || endpoint.dataFiles.size() > MaximumDataFiles)
            return false;
        for (std::size_t index = 0; index < endpoint.dataFiles.size(); ++index)
        {
            const DataFileChecksum& dataFile = endpoint.dataFiles[index];
            if (dataFile.name.empty()
                || dataFile.name.size() > MaximumDataFileNameBytes)
                return false;
            for (std::size_t other = 0; other < index; ++other)
            {
                if (endpoint.dataFiles[other].name == dataFile.name)
                    return false;
            }
        }
        return true;
    }

    EndpointStatus parseEndpointConfig(
        const std::string_view text, Endpoint& endpoint,
        const std::vector<DataFileChecksum>* const activeDataFiles)
    {
        Endpoint parsed;
        bool sawHost = false;
        bool sawPort = false;
        bool sawPlayerName = false;
        bool sawServerPassword = false;
        bool sawAccountPassword = false;

        std::size_t offset = 0;
        while (offset <= text.size())
        {
            const std::size_t end = text.find('\n', offset);
            const std::size_t count = end == std::string_view::npos
                ? text.size() - offset : end - offset;
            std::string_view line = trim(text.substr(offset, count));
            offset = end == std::string_view::npos ? text.size() + 1 : end + 1;
            if (line.empty() || line.front() == '#')
                continue;

            const std::size_t separator = line.find('=');
            if (separator == std::string_view::npos)
                continue;
            const std::string_view key = trim(line.substr(0, separator));
            const std::string_view value = trim(line.substr(separator + 1));
            if (key == "tes3mp-host")
            {
                if (sawHost)
                    return EndpointStatus::DuplicateHost;
                sawHost = true;
                if (!validHost(value))
                    return EndpointStatus::InvalidHost;
                parsed.host.assign(value.data(), value.size());
            }
            else if (key == "tes3mp-port")
            {
                if (sawPort)
                    return EndpointStatus::DuplicatePort;
                sawPort = true;
                if (!parsePort(value, parsed.port))
                    return EndpointStatus::InvalidPort;
            }
            else if (key == "tes3mp-player-name")
            {
                if (sawPlayerName)
                    return EndpointStatus::DuplicatePlayerName;
                sawPlayerName = true;
                if (value.empty() || value.size() > MaximumNameBytes)
                    return EndpointStatus::InvalidPlayerName;
                parsed.playerName.assign(value.data(), value.size());
            }
            else if (key == "tes3mp-password")
            {
                if (sawServerPassword)
                    return EndpointStatus::DuplicateServerPassword;
                sawServerPassword = true;
                if (value.size() > MaximumPasswordBytes)
                    return EndpointStatus::InvalidServerPassword;
                parsed.serverPassword.assign(value.data(), value.size());
            }
            else if (key == "tes3mp-account-password")
            {
                if (sawAccountPassword)
                    return EndpointStatus::DuplicateAccountPassword;
                sawAccountPassword = true;
                if (value.empty() || value.size() > MaximumPasswordBytes)
                    return EndpointStatus::InvalidAccountPassword;
                parsed.accountPassword.assign(value.data(), value.size());
            }
            else if (key == "tes3mp-data-file" && activeDataFiles == nullptr)
            {
                const EndpointStatus status = parseDataFile(value, parsed);
                if (status != EndpointStatus::Ready)
                    return status;
            }
        }

        if (!sawHost)
            return EndpointStatus::MissingHost;
        if (activeDataFiles != nullptr) parsed.dataFiles = *activeDataFiles;
        if (parsed.dataFiles.empty())
            return EndpointStatus::MissingDataFile;
        if (!isValid(parsed))
            return EndpointStatus::InvalidHost;
        endpoint = parsed;
        return EndpointStatus::Ready;
    }

    EndpointStatus loadEndpointConfig(
        const char* const path, Endpoint& endpoint,
        const std::vector<DataFileChecksum>* const activeDataFiles)
    {
        if (path == nullptr || *path == '\0')
            return EndpointStatus::FileNotFound;
        const bool interactive = activeDataFiles != nullptr && std::string_view(path) == InteractiveEngineConfig;
        return ClientProfile::load(path, interactive ? InteractiveClientProfile : nullptr, endpoint, activeDataFiles);
    }

    const char* endpointStatusName(const EndpointStatus status) noexcept
    {
        switch (status)
        {
            case EndpointStatus::Ready: return "ready";
            case EndpointStatus::FileNotFound: return "file_not_found";
            case EndpointStatus::FileTooLarge: return "file_too_large";
            case EndpointStatus::ReadFailed: return "read_failed";
            case EndpointStatus::MissingHost: return "missing_host";
            case EndpointStatus::InvalidHost: return "invalid_host";
            case EndpointStatus::InvalidPort: return "invalid_port";
            case EndpointStatus::InvalidPlayerName:
                return "invalid_player_name";
            case EndpointStatus::InvalidServerPassword:
                return "invalid_server_password";
            case EndpointStatus::InvalidAccountPassword:
                return "invalid_account_password";
            case EndpointStatus::MissingDataFile:
                return "missing_data_file";
            case EndpointStatus::InvalidDataFile:
                return "invalid_data_file";
            case EndpointStatus::DuplicateDataFile:
                return "duplicate_data_file";
            case EndpointStatus::TooManyDataFiles:
                return "too_many_data_files";
            case EndpointStatus::DuplicateHost: return "duplicate_host";
            case EndpointStatus::DuplicatePort: return "duplicate_port";
            case EndpointStatus::DuplicatePlayerName:
                return "duplicate_player_name";
            case EndpointStatus::DuplicateServerPassword:
                return "duplicate_server_password";
            case EndpointStatus::DuplicateAccountPassword:
                return "duplicate_account_password";
        }
        return "invalid_status";
    }
}
