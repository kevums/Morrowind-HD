#include <cstdlib>
#include <malloc.h>
#include <new>
extern "C" size_t heapUsed() { return mallinfo2().uordblks; }
