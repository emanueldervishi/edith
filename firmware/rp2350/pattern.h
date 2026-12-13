#pragma once
#include <stdint.h>
#define EDITH_WIDTH 640
#define EDITH_HEIGHT 480
extern uint8_t edith_framebuffer[EDITH_WIDTH * EDITH_HEIGHT];
void edith_init(void);
void edith_poll(void);
