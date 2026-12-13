#include "pattern.h"
#include "hardware/i2c.h"
#include "hardware/uart.h"
#include "pico/stdlib.h"
#include <stdio.h>

uint8_t edith_framebuffer[EDITH_WIDTH * EDITH_HEIGHT] __attribute__((aligned(4)));

static void init_i2c(i2c_inst_t *bus, unsigned sda, unsigned scl) {
    i2c_init(bus, 100000);
    gpio_set_function(sda, GPIO_FUNC_I2C);
    gpio_set_function(scl, GPIO_FUNC_I2C);
}

static void read_imu_id(void) {
    uint8_t reg = 0x0f;
    uint8_t id;
    if (i2c_write_timeout_us(i2c1, 0x6a, &reg, 1, true, 2000) == 1 &&
        i2c_read_timeout_us(i2c1, 0x6a, &id, 1, false, 2000) == 1) {
        printf("IMU WHO_AM_I 0x%02x\n", id);
    } else {
        puts("ERR IMU I2C");
    }
}

static void read_edid(void) {
    static const uint8_t header[] = {0x00, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0x00};
    uint8_t offset = 0;
    uint8_t block[128];
    if (!gpio_get(20)) {
        puts("ERR HPD LOW");
        return;
    }
    if (i2c_write_timeout_us(i2c0, 0x50, &offset, 1, true, 5000) != 1 ||
        i2c_read_timeout_us(i2c0, 0x50, block, sizeof(block), false, 30000) != sizeof(block)) {
        puts("ERR EDID I2C");
        return;
    }
    uint8_t checksum = 0;
    bool header_ok = true;
    for (unsigned i = 0; i < sizeof(header); ++i) header_ok &= block[i] == header[i];
    for (unsigned i = 0; i < sizeof(block); ++i) {
        checksum += block[i];
        printf("%02x%s", block[i], i % 16 == 15 ? "\n" : " ");
    }
    printf("EDID %s\n", header_ok && checksum == 0 ? "OK" : "INVALID");
}

void edith_init(void) {
    // R occupy bits 2:0, G bits 7:5, B bits 4:3 in the SDK example.
    static const uint8_t bars[8] = {0xff, 0xe7, 0xf8, 0xe0, 0x1f, 0x07, 0x18, 0};
    for (unsigned y = 0; y < EDITH_HEIGHT; ++y) {
        for (unsigned x = 0; x < EDITH_WIDTH; ++x) {
            edith_framebuffer[y * EDITH_WIDTH + x] = bars[x / 80];
        }
    }
    stdio_init_all();
    uart_init(uart0, 115200);
    for (unsigned pin = 0; pin < 4; ++pin) gpio_set_function(pin, GPIO_FUNC_UART);
    uart_set_hw_flow(uart0, true, true);
    init_i2c(i2c0, 4, 5);
    init_i2c(i2c1, 6, 7);
    gpio_init(9);
    gpio_pull_up(9);
    gpio_init(20);
    gpio_init(25);
    gpio_put(25, false);
    gpio_set_dir(25, GPIO_OUT);
}

void edith_poll(void) {
    // Tilde escapes are local. All other bytes go to the S3 without dropping
    // bytes when UART flow control pauses the transfer.
    static bool local;
    static int ch = PICO_ERROR_TIMEOUT;
    if (ch < 0) ch = getchar_timeout_us(0);
    if (ch >= 0) {
        if (local) {
            if (ch == 'i') read_imu_id();
            else if (ch == 'e') read_edid();
            else if (ch == 'b') printf("BUTTON %s\n", gpio_get(9) ? "UP" : "DOWN");
            else puts("LOCAL COMMANDS: ~i IMU, ~e EDID, ~b BUTTON");
            local = false;
            ch = PICO_ERROR_TIMEOUT;
        } else if (ch == '~') {
            local = true;
            ch = PICO_ERROR_TIMEOUT;
        } else if (uart_is_writable(uart0)) {
            uart_putc_raw(uart0, (char)ch);
            ch = PICO_ERROR_TIMEOUT;
        }
    }
    if (uart_is_readable(uart0)) putchar_raw(uart_getc(uart0));
    tight_loop_contents();
}
