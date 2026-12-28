/* Compile the actual driver topology functions, with ioPad/event boundaries mocked.
 * This checks SDL's connection-ID contract, not Bluetooth timeout on hardware. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>

typedef uint32_t Uint32;
typedef int32_t SDL_JoystickID;
#define MAX_PORT_NUM 7
#define NAMESIZE 10
#define SDL_zero(value) memset(&(value), 0, sizeof(value))
#define pdprintf(...) ((void)0)
typedef struct { unsigned int max, connected, port_status[MAX_PORT_NUM]; } padInfo2;
typedef struct { int unused; } padData;
static Uint32 mockPorts;
static int infoError;
static SDL_JoystickID nextId = 100;
static SDL_JoystickID additions[256], removals[256];
static unsigned int addCount, removeCount;
static int ioPadInit(unsigned int ports) { return ports == MAX_PORT_NUM ? 0 : -1; }
static int ioPadGetInfo2(padInfo2* info)
{
    if (infoError) return -1;
    info->max = MAX_PORT_NUM;
    for (unsigned int i = 0; i < MAX_PORT_NUM; ++i) {
        info->port_status[i] = (mockPorts >> i) & 1;
        info->connected += info->port_status[i];
    }
    return 0;
}
static int SDL_SetError(const char* format, ...) { (void)format; return -1; }
static SDL_JoystickID SDL_GetNextJoystickInstanceID(void) { return nextId++; }
static void SDL_PrivateJoystickAdded(SDL_JoystickID id) { additions[addCount++] = id; }
static void SDL_PrivateJoystickRemoved(SDL_JoystickID id) { removals[removeCount++] = id; }

#include "driver_topology.c"

static int failures;
static void check(const char* name, int passed)
{
    printf("WP1312_CONNECTION_ID case=%s passed=%d\n", name, !!passed);
    failures += !passed;
}
int main(void)
{
    /* Ensure the core's allocator participates even in the original control. */
    (void)SDL_GetNextJoystickInstanceID();
    mockPorts = (1U << 0) | (1U << 4);
    SDL_SYS_JoystickInit();
    const SDL_JoystickID first = SDL_SYS_JoystickGetDeviceInstanceID(0);
    const SDL_JoystickID retained = SDL_SYS_JoystickGetDeviceInstanceID(1);
    check("initial_sparse_slots", SDL_SYS_JoystickGetCount() == 2
        && joy_data[0].port == 0 && joy_data[1].port == 4
        && first != retained && addCount == 2
        && additions[0] == first && additions[1] == retained);
    SDL_SYS_JoystickDetect();
    check("unchanged_topology_silent", addCount == 2 && removeCount == 0);
    mockPorts = 1U << 4;
    SDL_SYS_JoystickDetect();
    check("remove_keeps_other_connection", removeCount == 1 && removals[0] == first
        && SDL_SYS_JoystickGetCount() == 1 && joy_data[0].port == 4
        && SDL_SYS_JoystickGetDeviceInstanceID(0) == retained);
    mockPorts |= 1U << 0;
    SDL_SYS_JoystickDetect();
    const SDL_JoystickID replacement = SDL_SYS_JoystickGetDeviceInstanceID(0);
    check("reconnect_has_fresh_id", replacement != first && replacement != retained
        && additions[2] == replacement && addCount == 3
        && SDL_SYS_JoystickGetDeviceInstanceID(1) == retained);
    mockPorts = 1U << 4;
    SDL_SYS_JoystickDetect();
    check("removal_names_replacement", removeCount == 2 && removals[1] == replacement);
    infoError = 1;
    mockPorts = 0;
    SDL_SYS_JoystickDetect();
    check("query_failure_preserves_topology", SDL_SYS_JoystickGetCount() == 1
        && SDL_SYS_JoystickGetDeviceInstanceID(0) == retained && removeCount == 2);
    infoError = 0;
    mockPorts = 1U << 4;
    SDL_JoystickID prior = replacement;
    int allFresh = 1;
    for (unsigned int i = 0; i < 64; ++i) {
        mockPorts |= 1U;
        SDL_SYS_JoystickDetect();
        const SDL_JoystickID current = SDL_SYS_JoystickGetDeviceInstanceID(0);
        allFresh &= current != first && current != prior && current != retained;
        allFresh &= SDL_SYS_JoystickGetDeviceInstanceID(1) == retained;
        prior = current;
        mockPorts &= ~1U;
        SDL_SYS_JoystickDetect();
        allFresh &= removals[removeCount - 1] == current;
    }
    check("64_reconnections_keep_distinct_lifetimes", allFresh);
    SDL_SYS_JoystickQuit();
    mockPorts = 1U << 4;
    SDL_SYS_JoystickInit();
    check("reinit_has_fresh_id", SDL_SYS_JoystickGetDeviceInstanceID(0) != retained);
    return failures ? 1 : 0;
}
