/* The driver body is compiled unchanged. SDL/PSL1GHT calls and types below
   are a host boundary model, not a test of the console ABI or OSK UI. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
typedef int SDL_bool;
typedef uint16_t Uint16;
typedef uint32_t Uint32;
typedef int32_t s32;
typedef uint64_t u64;
typedef uint32_t sys_mem_container_t;
typedef struct { int unused; } SDL_Window;
typedef struct { SDL_Window *fullscreen_window; } SDL_VideoDisplay;
typedef struct { int num_displays; SDL_VideoDisplay *displays; } SDL_VideoDevice;
#define _THIS SDL_VideoDevice *_this
#define SDL_TRUE 1
#define SDL_FALSE 0
#define SDL_PRESSED 1
#define SDL_RELEASED 0
#define SDL_SCANCODE_RETURN 40
#define SDL_WINDOWEVENT_LEAVE 11
#define SDL_WINDOWEVENT_ENTER 10
#define SDL_zero(x) memset(&(x), 0, sizeof(x))
#define SDL_memcpy memcpy
#define SDL_strlen strlen
#define deprintf(level, ...) ((void)(level))
enum { OSK_OK, OSK_NO_TEXT, OSK_CANCELED };
enum { OSK_PANEL_TYPE_DEFAULT, OSK_PROHIBIT_RETURN, OSK_DEVICE_PAD,
    OSK_FULLKEY_PANEL, OSK_INITIAL_FULLKEY_PANEL,
    OSK_LAYOUTMODE_HORIZONTAL_ALIGN_CENTER = 8, OSK_LAYOUTMODE_VERTICAL_ALIGN_CENTER = 16 };
enum { SYSUTIL_EVENT_SLOT0, SYSUTIL_EXIT_GAME, SYSUTIL_MENU_OPEN, SYSUTIL_MENU_CLOSE,
    SYSUTIL_DRAW_BEGIN, SYSUTIL_DRAW_END, SYSUTIL_OSK_LOADED, SYSUTIL_OSK_DONE,
    SYSUTIL_OSK_INPUT_CANCELED, SYSUTIL_OSK_INPUT_ENTERED, SYSUTIL_OSK_UNLOADED };
typedef struct { Uint16 *message, *startText; int maxLength; } oskInputFieldInfo;
typedef struct { int allowedPanels, firstViewPanel; struct { float x, y; } controlPoint; int prohibitFlags; } oskParam;
typedef struct { int res, len; Uint16 *str; } oskCallbackReturnParam;

static int loads, aborts, unloads, creates, destroys, texts, physical, keys;
static int load_result, abort_result, unload_result, create_result;
static char submitted[1025];
static void (*callback)(u64, u64, void *);
static void *callback_data;
static u64 queued_event;
static SDL_VideoDevice device;
static oskCallbackReturnParam *pending_output;
static int SDL_SetError(const char *s, ...) { (void)s; return -1; }
static const char *SDL_GetError(void) { return "mock failure"; }
static void SDL_ClearError(void) {}
static char *SDL_UCS4ToUTF8(Uint32 c, char *s) {
    if (c < 0x80) *s++ = c;
    else if (c < 0x800) { *s++ = 0xc0 | (c >> 6); *s++ = 0x80 | (c & 63); }
    else if (c < 0x10000) { *s++ = 0xe0 | (c >> 12); *s++ = 0x80 | ((c >> 6) & 63); *s++ = 0x80 | (c & 63); }
    else { *s++ = 0xf0 | (c >> 18); *s++ = 0x80 | ((c >> 12) & 63); *s++ = 0x80 | ((c >> 6) & 63); *s++ = 0x80 | (c & 63); }
    return s;
}
static void SDL_SendKeyboardText(const char *s) { ++texts; snprintf(submitted, sizeof(submitted), "%s", s); }
static void SDL_SendKeyboardKey(int a, int b) { (void)a; (void)b; ++keys; }
static void SDL_SendQuit(void) {}
static void SDL_SendWindowEvent(SDL_Window *w, int a, int b, int c) { (void)w; (void)a; (void)b; (void)c; }
static int sysMemContainerCreate(sys_mem_container_t *p, unsigned size) {
    ++creates; if (size != 2 * 1024 * 1024) abort(); *p = 42; return create_result;
}
static int sysMemContainerDestroy(sys_mem_container_t p) { if (p != 42) abort(); ++destroys; return 0; }
static int oskSetInitialInputDevice(int v) { (void)v; return 0; }
static int oskSetKeyLayoutOption(int v) { (void)v; return 0; }
static int oskSetInitialKeyLayout(int v) { (void)v; return 0; }
static int oskSetLayoutMode(int v) { (void)v; return 0; }
static int oskLoadAsync(sys_mem_container_t p, oskParam *param, oskInputFieldInfo *input) {
    (void)param; if (p != 42 || input->maxLength != 255) abort(); ++loads; return load_result;
}
static int oskAbort(void) { ++aborts; return abort_result; }
static int oskUnloadAsync(oskCallbackReturnParam *out) { ++unloads; pending_output = out; return unload_result; }
static int sysUtilRegisterCallback(int n, void (*cb)(u64,u64,void*), void *data) {
    (void)n; callback = cb; callback_data = data; return 0;
}
static void sysUtilUnregisterCallback(int n) { (void)n; callback = NULL; }
static void sysUtilCheckCallback(void) {
    u64 next = queued_event; queued_event = 0; if (next && callback) callback(next, 0, callback_data);
}
static void OpenMWPS3_RecordSdlVideoStage(unsigned a, int b) { (void)a; (void)b; }
static SDL_bool PSL1GHT_HasPhysicalKeyboard(_THIS) { (void)_this; return physical; }
static void PSL1GHT_InitKeyboard(_THIS) { (void)_this; }
static void PSL1GHT_PumpKeyboard(_THIS) { (void)_this; }
static void PSL1GHT_QuitKeyboard(_THIS) { (void)_this; }
static void PSL1GHT_InitMouse(_THIS) { (void)_this; }
static void PSL1GHT_PumpMouse(_THIS) { (void)_this; }
static void PSL1GHT_QuitMouse(_THIS) { (void)_this; }
static FILE *disabled_sentinel(const char *name, const char *mode) { (void)name; (void)mode; return NULL; }
#define fopen disabled_sentinel
#include WP1356_DRIVER_BODY
#undef fopen

static void pump(void) { PSL1GHT_PumpEvents(&device); }
static void begin(void) { PSL1GHT_BeginOsk(&device); }
static void end(void) { PSL1GHT_EndOsk(&device); }
static void event(u64 status) { queued_event = status; pump(); }
static void reset(void) {
    loads = aborts = unloads = creates = destroys = texts = keys = physical = 0;
    load_result = abort_result = unload_result = create_result = 0;
    queued_event = 0; pending_output = NULL; submitted[0] = 0;
    PSL1GHT_InitSysEvent(&device);
}
static int failures;
static void check(const char *name, int pass) {
    printf("WP1356_OSK_CASE name=%s passed=%d\n", name, !!pass);
    if (!pass) ++failures;
}
static void output(int result, const Uint16 *value) {
    if (!pending_output) abort();
    pending_output->res = result;
    for (int i = 0; i < 255; ++i) { pending_output->str[i] = value[i]; if (!value[i]) break; }
}

int main(void) {
    const Uint16 name[] = { 'A', 0xd83d, 0xde00, 0 };
    const Uint16 empty[] = { 0 };
    int before;
    reset(); begin(); end(); begin(); before = loads; pump();
    check("construction_focus_churn", before == 0 && loads == 1 && aborts == 0 && PSL1GHT_IsOskActive(&device));

    reset(); begin(); pump(); end(); begin(); pump();
    check("active_focus_churn", loads == 1 && aborts == 0);

    reset(); begin(); end(); pump();
    check("canceled_before_open", loads == 0 && aborts == 0 && !PSL1GHT_IsOskActive(&device));

    reset(); begin(); pump(); end(); pump(); event(SYSUTIL_OSK_DONE);
    begin(); pump(); before = loads;
    output(OSK_CANCELED, empty); event(SYSUTIL_OSK_UNLOADED);
    check("reopen_after_unload", before == 1 && loads == 2 && aborts == 1 && destroys == 1 && texts == 0);

    reset(); begin(); pump(); event(SYSUTIL_OSK_DONE); output(OSK_OK, name);
    event(SYSUTIL_OSK_UNLOADED); pump(); pump();
    check("normal_utf8_commit_once", texts == 1 && !strcmp(submitted, "A\xf0\x9f\x98\x80") && loads == 1 && destroys == 1 && keys == 0);

    reset(); begin(); pump(); event(SYSUTIL_OSK_INPUT_CANCELED); output(OSK_CANCELED, empty);
    event(SYSUTIL_OSK_UNLOADED); pump();
    check("user_cancel_stays_closed", texts == 0 && loads == 1 && destroys == 1 && !PSL1GHT_IsOskActive(&device));

    reset(); begin(); physical = 1; pump();
    check("keyboard_arrives_before_pump", loads == 0 && !PSL1GHT_IsOskActive(&device));

    reset(); load_result = -1; begin(); pump(); pump(); before = loads;
    load_result = 0; begin(); pump();
    check("load_failure_bounded_retry", before == 1 && loads == 2 && creates == 1 && PSL1GHT_IsOskActive(&device));

    reset(); begin(); pump(); unload_result = -1; event(SYSUTIL_OSK_DONE); pump();
    before = destroys; unload_result = 0; event(SYSUTIL_OSK_DONE); output(OSK_OK, name); event(SYSUTIL_OSK_UNLOADED);
    check("unload_failure_retains_storage", before == 0 && unloads == 2 && destroys == 1 && texts == 1);

    reset(); begin(); pump(); abort_result = -1; end(); pump(); pump();
    before = aborts; abort_result = 0; end(); pump();
    check("abort_failure_bounded_retry", before == 1 && aborts == 2 && destroys == 0);

    reset(); begin(); pump(); event(SYSUTIL_OSK_DONE); output(OSK_OK, name);
    end(); event(SYSUTIL_OSK_UNLOADED);
    check("focus_lost_before_commit_delivery", texts == 0 && destroys == 1);

    reset(); begin(); PSL1GHT_QuitSysEvent(&device);
    check("quit_cancels_pending_open", loads == 0 && destroys == 1);

    reset(); PSL1GHT_QuitSysEvent(&device); creates = destroys = 0;
    create_result = -1; begin(); pump(); pump(); before = creates;
    create_result = 0; begin(); pump();
    check("container_failure_bounded_retry", before == 1 && creates == 2 && loads == 1 && PSL1GHT_IsOskActive(&device));
    return failures ? 1 : 0;
}
