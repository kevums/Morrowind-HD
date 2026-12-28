#include "MyGuiContract.hpp"

#include <MyGUI_Align.h>
#include <MyGUI_Colour.h>
#include <MyGUI_DataMemoryStream.h>
#include <MyGUI_Prerequest.h>
#include <MyGUI_ResourceTrueTypeFont.h>
#include <MyGUI_Types.h>
#include <MyGUI_UString.h>
#include <MyGUI_XmlDocument.h>

#include <ft2build.h>
#include FT_FREETYPE_H

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);
    constexpr char sXml[] =
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<UI mode=\"move\"><Pane name=\"inventory\"/></UI>\n";

#ifdef __PSL1GHT__
    constexpr char sResultPath[] = "/dev_hdd0/tmp/openmw_ps3_wp440_mygui.txt";
#endif

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    [[maybe_unused]] void printStage(const char* stage)
    {
        std::printf("OPENMW_PS3_WP440_MYGUI_STAGE %s\n", stage);
        std::fflush(stdout);
    }

    [[maybe_unused]] bool unicodeContract()
    {
        constexpr char utf8[] = "Vvardenfell \xE2\x98\x85";
        const MyGUI::UString value(utf8);
        return value.length() == 13 && value.asUTF8() == utf8
            && value.at(12) == UINT32_C(0x2605);
    }

    [[maybe_unused]] bool xmlContract(std::uint32_t& xmlBytes)
    {
        std::vector<unsigned char> bytes(sXml, sXml + sizeof(sXml));
        MyGUI::DataMemoryStream stream(bytes.data(), sizeof(sXml) - 1);
        xmlBytes = static_cast<std::uint32_t>(stream.size());
        MyGUI::xml::Document document;
        if (!document.open(&stream))
            return false;
        MyGUI::xml::ElementPtr root = document.getRoot();
        if (root == nullptr || root->getName() != "UI"
            || root->findAttribute("mode") != "move")
            return false;
        MyGUI::xml::ElementEnumerator children = root->getElementEnumerator();
        if (!children.next("Pane") || children->findAttribute("name") != "inventory")
            return false;
        std::ostringstream output;
        return document.save(output)
            && output.str().find("name=\"inventory\"") != std::string::npos;
    }

    [[maybe_unused]] bool valueParsingContract()
    {
        const MyGUI::IntCoord pane = MyGUI::IntCoord::parse("16 32 640 480");
        const MyGUI::Align alignment = MyGUI::Align::parse("HStretch Top");
        const MyGUI::Colour colour = MyGUI::Colour::parse("0.25 0.5 0.75 1");
        return pane.left == 16 && pane.top == 32 && pane.width == 640
            && pane.height == 480 && pane.right() == 656 && pane.bottom() == 512
            && alignment.isHStretch() && alignment.isTop()
            && colour == MyGUI::Colour(0.25F, 0.5F, 0.75F, 1.0F);
    }

    [[maybe_unused]] bool memoryStreamContract()
    {
        constexpr char payload[] = "move-ui\nfixed-panes\n";
        std::vector<unsigned char> bytes(payload, payload + sizeof(payload));
        MyGUI::DataMemoryStream stream(bytes.data(), sizeof(payload) - 1);
        std::string first;
        std::string second;
        stream.readline(first, '\n');
        stream.readline(second, '\n');
        char copied[sizeof(payload)]{};
        const std::size_t copiedBytes = stream.read(copied, sizeof(copied));
        return stream.size() == sizeof(payload) - 1 && first == "move-ui"
            && second == "fixed-panes" && copiedBytes == sizeof(payload) - 1
            && std::memcmp(copied, payload, sizeof(payload) - 1) == 0;
    }

    [[maybe_unused]] bool fontObjectContract()
    {
        MyGUI::ResourceTrueTypeFont font;
        font.setSource("openmw-font.ttf");
        font.setSize(18.0F);
        font.setResolution(96);
        font.setHinting("UseNative");
        font.setAntialias(true);
        font.setTabWidth(4.0F);
        font.addCodePointRange(32, 126);
        const auto& ranges = font.getCodePointRanges();
        return ranges.size() == 1 && ranges.front().first == 32
            && ranges.front().second == 126 && font.getTextureFont() == nullptr
            && font.getDefaultHeight() == 0;
    }

    [[maybe_unused]] bool freetypeContract()
    {
        FT_Library library = nullptr;
        if (FT_Init_FreeType(&library) != 0 || library == nullptr)
            return false;
        FT_Int major = 0;
        FT_Int minor = 0;
        FT_Int patch = 0;
        FT_Library_Version(library, &major, &minor, &patch);
        const bool passed = major >= 2 && minor >= 0 && patch >= 0;
        return FT_Done_FreeType(library) == 0 && passed;
    }

    void printResult(std::FILE* output, const OpenMWPS3MyGuiContractResult& result)
    {
        std::fprintf(output,
            "mygui_result passed=%u version=%u static=%u plugins_disabled=%u "
            "unicode=%u xml=%u values=%u memory_stream=%u font_object=%u "
            "freetype=%u xml_bytes=%u hash=%016llx\n",
            result.passed, result.version, result.staticBuildPassed,
            result.pluginsDisabledPassed, result.unicodePassed, result.xmlPassed,
            result.valueParsingPassed, result.memoryStreamPassed,
            result.fontObjectPassed, result.freetypePassed, result.xmlBytes,
            static_cast<unsigned long long>(result.semanticHash));
    }

    void writeResult(const OpenMWPS3MyGuiContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file = std::fopen(sResultPath, "wb");
        if (file == nullptr)
            return;
        printResult(file, result);
        std::fprintf(file, "OPENMW_PS3_WP440_MYGUI_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

OpenMWPS3MyGuiContractResult openmwPs3RunMyGuiContract()
{
    OpenMWPS3MyGuiContractResult result;
    result.version = MYGUI_VERSION;
#ifdef MYGUI_STATIC
    result.staticBuildPassed = 1;
#endif
#ifdef MYGUI_DISABLE_PLUGINS
    result.pluginsDisabledPassed = 1;
#endif
    try
    {
#if OPENMW_PS3_MYGUI_STARTUP_LEVEL < 1
        result.unicodePassed = 1;
        result.xmlPassed = 1;
        result.valueParsingPassed = 1;
        result.memoryStreamPassed = 1;
        result.fontObjectPassed = 1;
        result.freetypePassed = 1;
#else
        printStage("unicode");
        result.unicodePassed = unicodeContract() ? 1U : 0U;
#if OPENMW_PS3_MYGUI_STARTUP_LEVEL >= 2
        printStage("xml");
        result.xmlPassed = xmlContract(result.xmlBytes) ? 1U : 0U;
#else
        result.xmlPassed = 1;
#endif
#if OPENMW_PS3_MYGUI_STARTUP_LEVEL >= 3
        printStage("values");
        result.valueParsingPassed = valueParsingContract() ? 1U : 0U;
#else
        result.valueParsingPassed = 1;
#endif
#if OPENMW_PS3_MYGUI_STARTUP_LEVEL >= 4
        printStage("memory_stream");
        result.memoryStreamPassed = memoryStreamContract() ? 1U : 0U;
#else
        result.memoryStreamPassed = 1;
#endif
#if OPENMW_PS3_MYGUI_STARTUP_LEVEL >= 5
        printStage("font_object");
        result.fontObjectPassed = fontObjectContract() ? 1U : 0U;
#else
        result.fontObjectPassed = 1;
#endif
#if OPENMW_PS3_MYGUI_STARTUP_LEVEL >= 6
        printStage("freetype");
        result.freetypePassed = freetypeContract() ? 1U : 0U;
#else
        result.freetypePassed = 1;
#endif
        printStage("complete");
#endif
    }
    catch (...)
    {
    }
#if OPENMW_PS3_MYGUI_STARTUP_LEVEL >= 6
    result.passed = result.version == MYGUI_DEFINE_VERSION(3, 4, 3)
            && result.staticBuildPassed != 0 && result.pluginsDisabledPassed != 0
            && result.unicodePassed != 0 && result.xmlPassed != 0
            && result.valueParsingPassed != 0 && result.memoryStreamPassed != 0
            && result.fontObjectPassed != 0 && result.freetypePassed != 0
        ? 1U
        : 0U;
#else
    // Diagnostic startup levels isolate pre-main/link behavior only and must
    // never satisfy the certifying RPCS3 result matcher.
    result.passed = 0;
#endif

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.version);
    hashU32(result.semanticHash, result.staticBuildPassed);
    hashU32(result.semanticHash, result.pluginsDisabledPassed);
    hashU32(result.semanticHash, result.unicodePassed);
    hashU32(result.semanticHash, result.xmlPassed);
    hashU32(result.semanticHash, result.valueParsingPassed);
    hashU32(result.semanticHash, result.memoryStreamPassed);
    hashU32(result.semanticHash, result.fontObjectPassed);
    hashU32(result.semanticHash, result.freetypePassed);
    hashU32(result.semanticHash, result.xmlBytes);
    return result;
}

int main()
{
    const OpenMWPS3MyGuiContractResult result = openmwPs3RunMyGuiContract();
    std::printf("OPENMW_PS3_WP440_MYGUI schema=1\n");
    printResult(stdout, result);
    writeResult(result);
    std::printf("OPENMW_PS3_WP440_MYGUI_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
