#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

struct gcmContextData {};
struct gcmControlRegister { volatile std::uint32_t put, get, ref; };
struct ObservationStop {};
struct LabelCommand { unsigned label, value; bool backend; };
static unsigned gSleeps, gClockCalls, gStatusReads, gResets, gCompleteAt, gInterruptAt;
static std::uint32_t gLabel, gExpectedLabel, gCommandProgress, gBackendProgress;
static std::int64_t gNow;
static int gFlipResult;
static bool gClockError, gClockRollback, gFlushInterrupt, gMissingLabel, gMissingControl;
static std::string gEvents;
static std::vector<LabelCommand> gLabelCommands;
static gcmContextData gContext;
static gcmControlRegister gControl { 0x1234, 0x5678, 0x9abc };
static std::int64_t sysGetSystemTime()
{
    ++gClockCalls;
    if (gClockError) return -1;
    if (gClockRollback && gClockCalls == 3) gNow = 0;
    return gNow;
}
static int usleep(unsigned)
{
    ++gSleeps;
    gNow += 1000;
    if (gSleeps == gCompleteAt) gLabel = gExpectedLabel;
    if (gInterruptAt && gSleeps == gInterruptAt) throw ObservationStop{};
    return 0;
}
static std::uint32_t gcmGetFlipStatus() { ++gStatusReads; return gSleeps >= gCompleteAt ? 0 : 5; }
static void gcmResetFlipStatus() { ++gResets; gEvents += 'R'; }
static void rsxSetWriteBackendLabel(gcmContextData*, unsigned label, unsigned value)
{
    gEvents += 'L';
    if (label == 254) gExpectedLabel = value;
    else gLabelCommands.push_back({label, value, true});
}
static void rsxSetWriteCommandLabel(gcmContextData*, unsigned label, unsigned value)
{
    gEvents += 'C';
    gLabelCommands.push_back({label, value, false});
}
static void rsxFlushBuffer(gcmContextData*)
{
    gEvents += 'F';
    if (gFlushInterrupt) throw ObservationStop{};
    if (!gCompleteAt) gLabel = gExpectedLabel;
}
static std::uint32_t* gcmGetLabelAddress(unsigned label)
{
    if (label == 248) return &gCommandProgress;
    if (label == 249) return gMissingLabel ? nullptr : &gBackendProgress;
    return &gLabel;
}
static gcmControlRegister* gcmGetControlRegister() { return gMissingControl ? nullptr : &gControl; }
static int gcmSetFlip(gcmContextData*, unsigned) { gEvents += 'G'; return gFlipResult; }
static void gcmSetWaitFlip(gcmContextData*) { gEvents += 'W'; }
namespace OpenMWPS3::Renderer {
enum class RenderWorkKind { FlipWait, IdleWait };
struct RenderWorkScope { explicit RenderWorkScope(RenderWorkKind) {} };
}
