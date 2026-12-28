#include <sys/process.h>

/* The physical loader otherwise supplies a 64 KiB main stack. Bullet's
 * double-precision EPA solver needs more stack during initial player placement.
 * Match the 1 MiB stack used in the successful RPCS3 observations. The argument
 * here is bytes, as in PSL1GHT's graphics samples, not a spawn flag encoding. */
SYS_PROCESS_PARAM(1000, 0x100000);
