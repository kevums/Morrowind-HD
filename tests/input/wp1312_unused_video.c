/* SDL_internal.h defines the PS3 video flag to zero, while this source tree's
 * SDL_video.c tests it with #ifdef. Satisfy that unused link reference on the
 * host; fail immediately if a controller-only test ever enters video setup. */
#include "SDL_sysvideo.h"
#include <stdlib.h>
static SDL_VideoDevice *unexpected_video_create(void) { abort(); }
static int unexpected_message_box(const SDL_MessageBoxData *data, int *button)
{
    (void)data;
    (void)button;
    abort();
}
VideoBootStrap PSL1GHT_bootstrap = {
    "wp1312-unused", "Forbidden video path in input-only test",
    unexpected_video_create, unexpected_message_box
};
