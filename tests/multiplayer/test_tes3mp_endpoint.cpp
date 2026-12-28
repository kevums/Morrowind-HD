#include "Tes3mpEndpoint.hpp"

#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>

namespace
{
    int failures = 0;

    constexpr std::string_view DataFiles =
        "tes3mp-data-file=Morrowind.esm|7B6AF5B9\n"
        "tes3mp-data-file=Tribunal.esm|0xF481F334\n"
        "tes3mp-data-file=Bloodmoon.esm|43dd2132\n";

    void expect(const bool condition, const char* const message)
    {
        if (condition)
            return;
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }

    void expectStatus(const std::string_view config,
        const OpenMWPS3::Tes3mp::EndpointStatus expected,
        const char* const message)
    {
        OpenMWPS3::Tes3mp::Endpoint endpoint;
        const auto actual
            = OpenMWPS3::Tes3mp::parseEndpointConfig(config, endpoint);
        expect(actual == expected, message);
    }
}

int main()
{
    using namespace OpenMWPS3::Tes3mp;

    Endpoint endpoint;
    const auto parsed = parseEndpointConfig(
        "# normal OpenMW settings remain ignored\r\n"
        "data=/app_home/data\r\n"
        "tes3mp-host = 192.168.1.25\r\n"
        "tes3mp-port=25566\r\n"
        "tes3mp-player-name = Nerevarine\r\n"
        "tes3mp-password = secret phrase\r\n"
        "tes3mp-account-password = unique account phrase\r\n"
        "tes3mp-data-file=Morrowind.esm|7B6AF5B9\r\n"
        "tes3mp-data-file=Tribunal.esm|0xF481F334\r\n"
        "tes3mp-data-file=Bloodmoon.esm|43dd2132\r\n",
        endpoint);
    expect(parsed == EndpointStatus::Ready, "valid config is accepted");
    expect(endpoint.host == "192.168.1.25", "host is parsed");
    expect(endpoint.port == 25566, "port is parsed");
    expect(endpoint.playerName == "Nerevarine", "name is parsed");
    expect(endpoint.serverPassword == "secret phrase",
        "password is parsed");
    expect(endpoint.accountPassword == "unique account phrase",
        "account password is parsed separately");
    expect(endpoint.dataFiles.size() == 3,
        "all data files are parsed");
    expect(endpoint.dataFiles[0].name == "Morrowind.esm"
            && endpoint.dataFiles[0].checksum == 0x7B6AF5B9U,
        "first data file retains name and checksum");
    expect(endpoint.dataFiles[1].name == "Tribunal.esm"
            && endpoint.dataFiles[1].checksum == 0xF481F334U,
        "optional checksum prefix is accepted");
    expect(endpoint.dataFiles[2].name == "Bloodmoon.esm"
            && endpoint.dataFiles[2].checksum == 0x43DD2132U,
        "lowercase checksum digits are accepted");
    expect(isValid(endpoint), "parsed endpoint is valid");

    Endpoint defaults;
    expect(parseEndpointConfig(
               std::string("tes3mp-host=localhost\n")
                   + std::string(DataFiles),
               defaults)
            == EndpointStatus::Ready,
        "minimal config uses endpoint defaults");
    expect(defaults.port == DefaultServerPort, "default port is retained");
    expect(defaults.playerName == DefaultPlayerName,
        "default player name is retained");
    expect(defaults.serverPassword == DefaultServerPassword,
        "default server password is retained");

    Endpoint generatedConfig;
    const std::string openMwSizedConfig
        = std::string(32U * 1024U, 'x')
        + "\ntes3mp-host=generated-config-server\n"
        + std::string(DataFiles);
    expect(parseEndpointConfig(openMwSizedConfig, generatedConfig)
            == EndpointStatus::Ready,
        "generated OpenMW-sized config is accepted");
    expect(generatedConfig.host == "generated-config-server",
        "TES3MP keys after generated OpenMW settings are parsed");

    expectStatus("", EndpointStatus::MissingHost, "host is required");
    expectStatus("tes3mp-host=host\n", EndpointStatus::MissingDataFile,
        "at least one data file is required");
    expectStatus("tes3mp-host=host\ntes3mp-data-file=no-separator\n",
        EndpointStatus::InvalidDataFile,
        "data file checksum separator is required");
    expectStatus("tes3mp-host=host\ntes3mp-data-file=file.esm|xyz\n",
        EndpointStatus::InvalidDataFile,
        "non-hexadecimal data file checksum is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-data-file=|1\n",
        EndpointStatus::InvalidDataFile,
        "empty data file name is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-data-file="
            + std::string(MaximumDataFileNameBytes + 1, 'd') + "|1\n",
        EndpointStatus::InvalidDataFile,
        "oversized data file name is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-data-file=file.esm|1\n"
                 "tes3mp-data-file=file.esm|2\n",
        EndpointStatus::DuplicateDataFile,
        "duplicate data file name is rejected");
    std::string tooManyDataFiles = "tes3mp-host=host\n";
    for (std::size_t index = 0; index <= MaximumDataFiles; ++index)
        tooManyDataFiles += "tes3mp-data-file=f" + std::to_string(index)
            + ".esm|1\n";
    expectStatus(tooManyDataFiles, EndpointStatus::TooManyDataFiles,
        "excess data files are rejected");
    expectStatus("tes3mp-host=bad host\n", EndpointStatus::InvalidHost,
        "whitespace in host is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-port=0\n",
        EndpointStatus::InvalidPort, "zero port is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-port=65536\n",
        EndpointStatus::InvalidPort, "overflowing port is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-port=12x\n",
        EndpointStatus::InvalidPort, "non-decimal port is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-player-name=\n",
        EndpointStatus::InvalidPlayerName, "empty player name is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-player-name="
            + std::string(MaximumNameBytes + 1, 'n'),
        EndpointStatus::InvalidPlayerName, "oversized player name is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-password="
            + std::string(MaximumPasswordBytes + 1, 'p'),
        EndpointStatus::InvalidServerPassword,
        "oversized password is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-account-password=\n",
        EndpointStatus::InvalidAccountPassword,
        "empty account password is rejected when explicitly configured");
    expectStatus("tes3mp-host=host\ntes3mp-account-password="
            + std::string(MaximumPasswordBytes + 1, 'p'),
        EndpointStatus::InvalidAccountPassword,
        "oversized account password is rejected");
    expectStatus("tes3mp-host=one\ntes3mp-host=two\n",
        EndpointStatus::DuplicateHost, "duplicate host is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-port=1\ntes3mp-port=2\n",
        EndpointStatus::DuplicatePort, "duplicate port is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-player-name=a\n"
                 "tes3mp-player-name=b\n",
        EndpointStatus::DuplicatePlayerName,
        "duplicate player name is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-password=a\n"
                 "tes3mp-password=b\n",
        EndpointStatus::DuplicateServerPassword,
        "duplicate password is rejected");
    expectStatus("tes3mp-host=host\ntes3mp-account-password=a\n"
                 "tes3mp-account-password=b\n",
        EndpointStatus::DuplicateAccountPassword,
        "duplicate account password is rejected");

    Endpoint invalid;
    invalid.host = "host";
    invalid.dataFiles.push_back({ "file.esm", 1 });
    invalid.playerName.clear();
    expect(!isValid(invalid), "programmatic invalid endpoint is rejected");
    invalid.playerName = DefaultPlayerName;
    invalid.dataFiles.push_back({ "file.esm", 2 });
    expect(!isValid(invalid),
        "programmatic duplicate data file is rejected");
    invalid.dataFiles[1].name.clear();
    expect(!isValid(invalid),
        "programmatic empty data file name is rejected");
    expect(std::string(endpointStatusName(EndpointStatus::Ready)) == "ready",
        "ready status has a stable name");
    expect(std::string(endpointStatusName(EndpointStatus::InvalidPort))
            == "invalid_port",
        "invalid port status has a stable name");

    const auto path = std::filesystem::temp_directory_path()
        / "openmw_ps3_tes3mp_endpoint_test.cfg";
    {
        std::ofstream output(path, std::ios::binary | std::ios::trunc);
        output << "tes3mp-host=file-server\n" << DataFiles;
    }
    Endpoint loaded;
    expect(loadEndpointConfig(path.string().c_str(), loaded)
            == EndpointStatus::Ready,
        "config file is loaded");
    expect(loaded.host == "file-server", "loaded host is retained");
    {
        std::ofstream output(path, std::ios::binary | std::ios::trunc);
        output << std::string(MaximumEndpointConfigBytes + 1, 'x');
    }
    expect(loadEndpointConfig(path.string().c_str(), loaded)
            == EndpointStatus::FileTooLarge,
        "oversized config file is rejected");
    std::error_code error;
    std::filesystem::remove(path, error);
    expect(loadEndpointConfig(path.string().c_str(), loaded)
            == EndpointStatus::FileNotFound,
        "missing config file is reported");

    if (failures != 0)
        std::cerr << failures << " endpoint checks failed\n";
    return failures == 0 ? 0 : 1;
}
