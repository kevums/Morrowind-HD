/* Real SDL core + real PSL1GHT driver; only the hardware ioPad boundary is mocked.
 * The retained owner models a consumer that has not closed its removed handle.
 * OpenMW/OICS and Bluetooth are not compiled or simulated by this test. */
#include "SDL.h"
#include <io/pad.h>
#include <stdio.h>
#include <string.h>

static unsigned int ports = 1;
static padData pad;
static int failures;

int ioPadInit(unsigned int count) { return count == MAX_PORT_NUM ? 0 : -1; }
int ioPadGetInfo2(padInfo2 *info)
{
    memset(info, 0, sizeof(*info));
    info->max = MAX_PORT_NUM;
    for (unsigned int i = 0; i < MAX_PORT_NUM; ++i) {
        info->port_status[i] = (ports >> i) & 1;
        info->connected += info->port_status[i];
    }
    return 0;
}
int ioPadGetData(unsigned int port, padData *data)
{
    if (!(ports & (1U << port))) return -1;
    *data = pad;
    return 0;
}
static void check(const char *name, int passed)
{
    printf("WP1312_SDL_CORE case=%s passed=%d\n", name, !!passed);
    failures += !passed;
}
static int event_count(Uint32 type, SDL_JoystickID id)
{
    SDL_Event event;
    int count = 0;
    while (SDL_PollEvent(&event))
        count += event.type == type && event.cdevice.which == id;
    return count;
}
static SDL_JoystickID controller_id(SDL_GameController *controller)
{
    return SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(controller));
}
int main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    pad.len = 8;
    pad.ANA_L_H = pad.ANA_L_V = pad.ANA_R_H = pad.ANA_R_V = 128;
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
    if (SDL_Init(SDL_INIT_GAMECONTROLLER) != 0 || SDL_NumJoysticks() != 1) {
        fprintf(stderr, "SDL initialization failed: %s\n", SDL_GetError());
        return 2;
    }
    SDL_GameController *first = SDL_GameControllerOpen(0);
    SDL_GameController *retained = SDL_GameControllerOpen(0);
    if (!first || !retained) {
        fprintf(stderr, "Controller mapping/open failed: %s\n", SDL_GetError());
        return 2;
    }
    const SDL_JoystickID old_id = controller_id(first);
    check("two_owners_share_initial_attached_handle", first == retained
          && SDL_GameControllerGetAttached(first));
    event_count(SDL_CONTROLLERDEVICEADDED, 0);
    pad.BTN_CROSS = 1;
    SDL_GameControllerUpdate();
    check("initial_button_works", SDL_GameControllerGetButton(first, SDL_CONTROLLER_BUTTON_A));
    pad.BTN_CROSS = 0;
    SDL_GameControllerUpdate();

    ports = 0;
    SDL_GameControllerUpdate();
    check("removal_event_names_old_connection", event_count(SDL_CONTROLLERDEVICEREMOVED, old_id) == 1);
    check("old_owner_detaches", !SDL_GameControllerGetAttached(retained));
    SDL_GameControllerClose(first); /* One owner deliberately remains. */
    ports = 1;
    SDL_GameControllerUpdate();
    check("readdition_event_names_device_index", event_count(SDL_CONTROLLERDEVICEADDED, 0) == 1);
    SDL_GameController *replacement = SDL_GameControllerOpen(0);
    if (!replacement) {
        fprintf(stderr, "Reopen failed: %s\n", SDL_GetError());
        return 2;
    }
    check("replacement_is_distinct_connection", replacement != retained && controller_id(replacement) != old_id);
    check("replacement_is_attached", SDL_GameControllerGetAttached(replacement));
    check("retained_old_owner_stays_detached", !SDL_GameControllerGetAttached(retained));
    pad.BTN_CROSS = 1;
    pad.ANA_L_H = 255;
    SDL_GameControllerUpdate();
    check("replacement_button_works", SDL_GameControllerGetButton(replacement, SDL_CONTROLLER_BUTTON_A));
    check("replacement_axis_works", SDL_GameControllerGetAxis(replacement, SDL_CONTROLLER_AXIS_LEFTX) == 32767);
    SDL_GameControllerClose(retained);
    SDL_GameControllerClose(replacement);
    check("balanced_owners_release_old_handle", SDL_JoystickFromInstanceID(old_id) == NULL);
    SDL_Quit();
    return failures ? 1 : 0;
}
