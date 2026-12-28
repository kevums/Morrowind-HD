/* Host-only ioPad boundary. Field layout is deliberately not a PS3 ABI model. */
#ifndef WP1312_MOCK_PAD_H
#define WP1312_MOCK_PAD_H
#include <stdint.h>
#define MAX_PORT_NUM 7
typedef struct { unsigned int max, connected, port_status[MAX_PORT_NUM]; } padInfo2;
typedef struct {
    unsigned int len;
    uint8_t ANA_L_H, ANA_L_V, ANA_R_H, ANA_R_V;
    uint8_t BTN_LEFT, BTN_DOWN, BTN_RIGHT, BTN_UP;
    uint8_t BTN_START, BTN_R3, BTN_L3, BTN_SELECT;
    uint8_t BTN_SQUARE, BTN_CROSS, BTN_CIRCLE, BTN_TRIANGLE;
    uint8_t BTN_R1, BTN_L1, BTN_R2, BTN_L2;
} padData;
int ioPadInit(unsigned int ports);
int ioPadGetInfo2(padInfo2 *info);
int ioPadGetData(unsigned int port, padData *data);
#endif
