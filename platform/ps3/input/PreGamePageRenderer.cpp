#include "PreGamePageRenderer.hpp"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Input
{
    namespace
    {
        constexpr std::uint32_t BackgroundTop = 0x09111fffU;
        constexpr std::uint32_t BackgroundBottom = 0x101b2dffU;
        constexpr std::uint32_t Card = 0x17263affU;
        constexpr std::uint32_t Row = 0x20334affU;
        constexpr std::uint32_t Highlight = 0x167f9fffU;
        constexpr std::uint32_t Accent = 0x39d6eaffU;
        constexpr std::uint32_t Foreground = 0xf4f8ffffU;
        constexpr std::uint32_t Muted = 0xa8b7c9ffU;
        constexpr std::uint32_t Ready = 0x5de39affU;
        constexpr std::uint32_t Warning = 0xffc857ffU;

        struct Rect
        {
            std::uint32_t x = 0;
            std::uint32_t y = 0;
            std::uint32_t width = 0;
            std::uint32_t height = 0;
        };

        std::uint32_t mix(std::uint32_t a, std::uint32_t b,
            std::uint32_t amount, std::uint32_t range)
        {
            if (range == 0)
                return a;
            std::uint32_t result = 0;
            for (unsigned int shift : { 0U, 8U, 16U, 24U })
            {
                const std::uint32_t left = (a >> shift) & 0xffU;
                const std::uint32_t right = (b >> shift) & 0xffU;
                const std::uint32_t channel
                    = (left * (range - amount) + right * amount) / range;
                result |= channel << shift;
            }
            return result;
        }

        void fill(const PreGamePixelSurface& surface, const Rect& input,
            std::uint32_t color)
        {
            const std::uint32_t x0 = std::min(input.x, surface.width);
            const std::uint32_t y0 = std::min(input.y, surface.height);
            const std::uint32_t x1
                = std::min(input.x + input.width, surface.width);
            const std::uint32_t y1
                = std::min(input.y + input.height, surface.height);
            for (std::uint32_t y = y0; y < y1; ++y)
            {
                std::fill_n(surface.pixels
                        + static_cast<std::size_t>(y) * surface.pitchPixels + x0,
                    x1 - x0, color);
            }
        }

        std::array<std::uint8_t, 7> glyph(char character)
        {
            switch (character)
            {
                case 'A': return { 14, 17, 17, 31, 17, 17, 17 };
                case 'B': return { 30, 17, 17, 30, 17, 17, 30 };
                case 'C': return { 14, 17, 16, 16, 16, 17, 14 };
                case 'D': return { 30, 17, 17, 17, 17, 17, 30 };
                case 'E': return { 31, 16, 16, 30, 16, 16, 31 };
                case 'F': return { 31, 16, 16, 30, 16, 16, 16 };
                case 'G': return { 14, 17, 16, 23, 17, 17, 15 };
                case 'H': return { 17, 17, 17, 31, 17, 17, 17 };
                case 'I': return { 14, 4, 4, 4, 4, 4, 14 };
                case 'J': return { 7, 2, 2, 2, 18, 18, 12 };
                case 'K': return { 17, 18, 20, 24, 20, 18, 17 };
                case 'L': return { 16, 16, 16, 16, 16, 16, 31 };
                case 'M': return { 17, 27, 21, 21, 17, 17, 17 };
                case 'N': return { 17, 25, 21, 19, 17, 17, 17 };
                case 'O': return { 14, 17, 17, 17, 17, 17, 14 };
                case 'P': return { 30, 17, 17, 30, 16, 16, 16 };
                case 'Q': return { 14, 17, 17, 17, 21, 18, 13 };
                case 'R': return { 30, 17, 17, 30, 20, 18, 17 };
                case 'S': return { 15, 16, 16, 14, 1, 1, 30 };
                case 'T': return { 31, 4, 4, 4, 4, 4, 4 };
                case 'U': return { 17, 17, 17, 17, 17, 17, 14 };
                case 'V': return { 17, 17, 17, 17, 17, 10, 4 };
                case 'W': return { 17, 17, 17, 17, 21, 21, 10 };
                case 'X': return { 17, 17, 10, 4, 10, 17, 17 };
                case 'Y': return { 17, 17, 10, 4, 4, 4, 4 };
                case 'Z': return { 31, 1, 2, 4, 8, 16, 31 };
                case '0': return { 14, 17, 19, 21, 25, 17, 14 };
                case '1': return { 4, 12, 4, 4, 4, 4, 14 };
                case '2': return { 14, 17, 1, 2, 4, 8, 31 };
                case '3': return { 30, 1, 1, 14, 1, 1, 30 };
                case '4': return { 2, 6, 10, 18, 31, 2, 2 };
                case '5': return { 31, 16, 16, 30, 1, 1, 30 };
                case '6': return { 14, 16, 16, 30, 17, 17, 14 };
                case '7': return { 31, 1, 2, 4, 8, 8, 8 };
                case '8': return { 14, 17, 17, 14, 17, 17, 14 };
                case '9': return { 14, 17, 17, 15, 1, 1, 14 };
                case '+': return { 0, 4, 4, 31, 4, 4, 0 };
                case '-': return { 0, 0, 0, 31, 0, 0, 0 };
                case '/': return { 1, 2, 2, 4, 8, 8, 16 };
                case ':': return { 0, 4, 4, 0, 4, 4, 0 };
                case '.': return { 0, 0, 0, 0, 0, 12, 12 };
                case '<': return { 2, 4, 8, 16, 8, 4, 2 };
                case '>': return { 8, 4, 2, 1, 2, 4, 8 };
                case ' ': return {};
                default: return { 31, 17, 21, 21, 21, 17, 31 };
            }
        }

        void drawText(const PreGamePixelSurface& surface, std::uint32_t x,
            std::uint32_t y, const char* text, std::uint32_t scale,
            std::uint32_t color, PreGameRenderResult& result)
        {
            if (text == nullptr || scale == 0)
                return;
            for (const char* character = text; *character != '\0'; ++character)
            {
                const std::array<std::uint8_t, 7> rows = glyph(*character);
                for (std::uint32_t row = 0; row < rows.size(); ++row)
                {
                    for (std::uint32_t column = 0; column < 5; ++column)
                    {
                        if ((rows[row] & (1U << (4U - column))) == 0)
                            continue;
                        const Rect pixel { x + column * scale,
                            y + row * scale, scale, scale };
                        fill(surface, pixel, color);
                        result.foregroundPixels += scale * scale;
                    }
                }
                x += 6 * scale;
            }
        }

        const char* profileText(InputProfile profile)
        {
            switch (profile)
            {
                case InputProfile::DualShock3: return "DUALSHOCK 3";
                case InputProfile::MoveNavigation: return "MOVE + NAV";
                case InputProfile::DualMove: return "DUAL MOVE";
            }
            return "INVALID";
        }

        const char* handText(Hand hand)
        {
            return hand == Hand::Left ? "LEFT" : "RIGHT";
        }

        const char* lookText(LookMode mode)
        {
            switch (mode)
            {
                case LookMode::Clutch: return "CLUTCH";
                case LookMode::Snap: return "SNAP";
                case LookMode::Smooth: return "SMOOTH";
            }
            return "INVALID";
        }

        const char* sessionText(SessionMode mode)
        {
            switch (mode)
            {
                case SessionMode::SinglePlayer: return "SINGLE PLAYER";
                case SessionMode::Tes3mp: return "TES3MP";
            }
            return "INVALID";
        }

        const char* rowLabel(PreGamePageRow row,
            const PreGameMenuView& menu)
        {
            switch (row)
            {
                case PreGamePageRow::Profile: return "CONTROL MODE";
                case PreGamePageRow::SessionMode: return "GAME MODE";
                case PreGamePageRow::Hand:
                    return menu.showTrackedHand ? "TRACKED HAND"
                                                : "DOMINANT HAND";
                case PreGamePageRow::LookMode: return "LOOK MODE";
                case PreGamePageRow::DisplayProfile:
                    return "DISPLAY PROFILE";
                case PreGamePageRow::StereoDepth:
                    return "STEREO DEPTH";
                case PreGamePageRow::GraphicsQuality:
                    return "GRAPHICS QUALITY";
                case PreGamePageRow::PresentationFilter:
                    return "VIDEO FILTER";
                case PreGamePageRow::Start: return "START GAME";
            }
            return "";
        }

        const char* rowValue(PreGamePageRow row,
            const PreGameMenuView& menu)
        {
            switch (row)
            {
                case PreGamePageRow::Profile:
                    return profileText(menu.selection.profile);
                case PreGamePageRow::SessionMode:
                    return sessionText(menu.selection.sessionMode);
                case PreGamePageRow::Hand:
                    return handText(menu.showTrackedHand
                            ? menu.selection.singleTrackedHand
                            : menu.selection.dominantHand);
                case PreGamePageRow::LookMode:
                    return lookText(menu.selection.lookMode);
                case PreGamePageRow::DisplayProfile:
                    return Renderer::displayProfileName(
                        menu.selection.displayProfile);
                case PreGamePageRow::StereoDepth:
                    return Renderer::stereoDepthScaleName(
                        menu.selection.stereoDepthStep);
                case PreGamePageRow::GraphicsQuality:
                    return Renderer::graphicsQualityPresetName(
                        menu.selection.graphicsQuality);
                case PreGamePageRow::PresentationFilter:
                    return Renderer::presentationFilterName(
                        menu.selection.presentationFilter);
                case PreGamePageRow::Start:
                    return menu.canStart ? "READY" : "WAITING";
            }
            return "";
        }

        const char* readinessText(RouteStatus status)
        {
            switch (status)
            {
                case RouteStatus::Ready: return "READY";
                case RouteStatus::DualShock3Required:
                    return "CONNECT DUALSHOCK 3";
                case RouteStatus::NavigationControllerRequired:
                    return "CONNECT NAVIGATION CONTROLLER";
                case RouteStatus::PlayStationEyeRequired:
                    return "CONNECT PLAYSTATION EYE";
                case RouteStatus::PrimaryMoveRequired:
                    return "CONNECT PRIMARY MOVE";
                case RouteStatus::SecondaryMoveRequired:
                    return "CONNECT SECONDARY MOVE";
                case RouteStatus::PrimaryMoveCalibrationRequired:
                    return "CALIBRATE PRIMARY MOVE";
                case RouteStatus::SecondaryMoveCalibrationRequired:
                    return "CALIBRATE SECONDARY MOVE";
                case RouteStatus::InvalidFrame: return "INVALID INPUT FRAME";
                case RouteStatus::InvalidConfiguration:
                    return "INVALID CONTROL PROFILE";
                case RouteStatus::NotStarted: return "INPUT NOT STARTED";
                case RouteStatus::TimestampRegressed:
                    return "INPUT CLOCK REGRESSED";
            }
            return "INPUT UNAVAILABLE";
        }

        const char* noticeText(PreGamePageNotice notice)
        {
            switch (notice)
            {
                case PreGamePageNotice::None: return nullptr;
                case PreGamePageNotice::DefaultsRestored:
                    return "DEFAULT SETTINGS RESTORED";
                case PreGamePageNotice::SettingSaved:
                    return "SETTING SAVED";
                case PreGamePageNotice::SettingNotSaved:
                    return "SETTING NOT SAVED";
                case PreGamePageNotice::PlayerReferenceRequired:
                    return "HOLD PRIMARY MOVE AT SHOULDER - POINT FORWARD";
                case PreGamePageNotice::GameplayHandoffReady:
                    return "GAMEPLAY HANDOFF READY";
            }
            return nullptr;
        }

        std::uint64_t hashSurface(const PreGamePixelSurface& surface)
        {
            std::uint64_t hash = 1469598103934665603ULL;
            for (std::uint32_t y = 0; y < surface.height; ++y)
            {
                const std::uint32_t* row = surface.pixels
                    + static_cast<std::size_t>(y) * surface.pitchPixels;
                for (std::uint32_t x = 0; x < surface.width; ++x)
                {
                    const std::uint32_t pixel = row[x];
                    for (unsigned int shift : { 24U, 16U, 8U, 0U })
                    {
                        hash ^= (pixel >> shift) & 0xffU;
                        hash *= 1099511628211ULL;
                    }
                }
            }
            return hash;
        }
    }

    PreGameRenderResult renderPreGamePage(const PreGamePageState& state,
        const PreGamePixelSurface& surface)
    {
        PreGameRenderResult result;
        if (surface.pixels == nullptr || surface.width < 640
            || surface.height < 360 || surface.pitchPixels < surface.width
            || state.visibleRowCount < 2
            || state.visibleRowCount > state.visibleRows.size()
            || state.focusedRowIndex >= state.visibleRowCount)
            return result;

        for (std::uint32_t y = 0; y < surface.height; ++y)
        {
            const std::uint32_t color = mix(BackgroundTop, BackgroundBottom,
                y, surface.height - 1);
            std::fill_n(surface.pixels
                    + static_cast<std::size_t>(y) * surface.pitchPixels,
                surface.width, color);
        }

        const std::uint32_t unit
            = std::max<std::uint32_t>(2, surface.height / 360);
        const std::uint32_t safeX = surface.width * 7 / 100;
        const std::uint32_t safeY = surface.height * 8 / 100;
        const std::uint32_t contentWidth = surface.width - safeX * 2;
        fill(surface, { safeX, safeY, unit * 3, surface.height - safeY * 2 },
            Accent);
        drawText(surface, safeX + unit * 10, safeY,
            "OPENMW PS3", unit * 3, Foreground, result);
        drawText(surface, safeX + unit * 10, safeY + unit * 27,
            "LAUNCH SETTINGS", unit * 2, Muted, result);

        const std::uint32_t cardY = safeY + unit * 55;
        const std::uint32_t cardHeight
            = surface.height - cardY - safeY - unit * 30;
        fill(surface, { safeX + unit * 8, cardY,
                          contentWidth - unit * 8, cardHeight }, Card);

        const std::uint32_t rowGap = unit * 6;
        const std::uint32_t availableRowsHeight
            = cardHeight - unit * 16
            - rowGap * static_cast<std::uint32_t>(state.visibleRowCount - 1);
        const std::uint32_t rowHeight = availableRowsHeight
            / static_cast<std::uint32_t>(state.visibleRowCount);
        for (std::size_t index = 0; index < state.visibleRowCount; ++index)
        {
            const std::uint32_t rowY = cardY + unit * 8
                + static_cast<std::uint32_t>(index) * (rowHeight + rowGap);
            const bool focused = index == state.focusedRowIndex;
            const Rect rowRect { safeX + unit * 16, rowY,
                contentWidth - unit * 24, rowHeight };
            fill(surface, rowRect, focused ? Highlight : Row);
            if (focused)
                result.highlightPixels += rowRect.width * rowRect.height;
            const PreGamePageRow row = state.visibleRows[index];
            const std::uint32_t textY
                = rowY + (rowHeight > unit * 14
                        ? (rowHeight - unit * 14) / 2 : 0);
            drawText(surface, rowRect.x + unit * 6, textY,
                rowLabel(row, state.menu), unit * 2,
                focused ? Foreground : Muted, result);
            drawText(surface, rowRect.x + rowRect.width * 52 / 100, textY,
                rowValue(row, state.menu), unit * 2,
                row == PreGamePageRow::Start && state.menu.canStart
                    ? Ready : Foreground,
                result);
        }

        const char* notice = noticeText(state.notice);
        const char* status = notice != nullptr
            ? notice : readinessText(state.menu.readiness);
        const bool positive = state.notice == PreGamePageNotice::SettingSaved
            || state.notice == PreGamePageNotice::GameplayHandoffReady
            || (state.notice == PreGamePageNotice::None
                && state.menu.readiness == RouteStatus::Ready);
        drawText(surface, safeX + unit * 10,
            surface.height - safeY - unit * 20, status, unit * 2,
            positive ? Ready : Warning, result);
        drawText(surface, surface.width * 58 / 100,
            surface.height - safeY - unit * 20,
            "D-PAD MOVE  CROSS SELECT", unit, Muted, result);

        result.fnv1a64 = hashSurface(surface);
        result.rendered = result.foregroundPixels != 0
            && result.highlightPixels != 0 && result.fnv1a64 != 0;
        return result;
    }
}
