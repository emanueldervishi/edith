#include <Arduino.h>
#include <BLEDevice.h>
#include <WiFi.h>
#include <esp_camera.h>
#include "edith_pins.h"

namespace {

constexpr unsigned long host_baud = 115200;
bool camera_ready;
char command[24];
size_t length;
bool discard_line;

bool start_camera() {
    if (camera_ready) return true;
    if (!psramFound()) return false;
    camera_config_t config{};
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;
    config.pin_d0 = CAM_Y2;
    config.pin_d1 = CAM_Y3;
    config.pin_d2 = CAM_Y4;
    config.pin_d3 = CAM_Y5;
    config.pin_d4 = CAM_Y6;
    config.pin_d5 = CAM_Y7;
    config.pin_d6 = CAM_Y8;
    config.pin_d7 = CAM_Y9;
    config.pin_xclk = CAM_XCLK_3V3;
    config.pin_pclk = CAM_PCLK;
    config.pin_vsync = CAM_VSYNC;
    config.pin_href = CAM_HREF;
    config.pin_sccb_sda = CAM_SDA;
    config.pin_sccb_scl = CAM_SCL;
    config.pin_pwdn = -1;
    config.pin_reset = -1;
    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;
    config.frame_size = FRAMESIZE_QVGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
    const esp_err_t result = esp_camera_init(&config);
    if (result != ESP_OK) Serial.printf("CAM_INIT 0x%x\n", result);
    camera_ready = result == ESP_OK;
    return camera_ready;
}

void capture() {
    if (!start_camera()) {
        Serial1.println("ERR CAMERA_INIT");
        return;
    }
    camera_fb_t *frame = esp_camera_fb_get();
    if (!frame) {
        Serial1.println("ERR CAMERA_FRAME");
        return;
    }
    const bool jpeg = frame->len >= 4 && frame->buf[0] == 0xff && frame->buf[1] == 0xd8;
    const size_t size = frame->len;
    esp_camera_fb_return(frame);
    if (jpeg) Serial1.printf("OK JPEG %u\n", static_cast<unsigned>(size));
    else Serial1.println("ERR CAMERA_JPEG");
}

void dispatch() {
    if (!strcmp(command, "PING")) Serial1.println("OK EDITH-S3");
    else if (!strcmp(command, "CAM")) capture();
    else if (!strcmp(command, "WIFI")) {
        WiFi.mode(WIFI_STA);
        const int count = WiFi.scanNetworks();
        if (count >= 0) Serial1.printf("OK WIFI %d\n", count);
        else Serial1.println("ERR WIFI_SCAN");
        WiFi.scanDelete();
    } else if (!strcmp(command, "BLE")) {
        static bool initialized = false;
        if (!initialized) {
            BLEDevice::init("EDITH Rev C");
            BLEDevice::getAdvertising()->start();
            initialized = true;
        }
        Serial1.println("OK BLE");
    } else Serial1.println("ERR UNKNOWN_COMMAND");
}
}

void setup() {
    Serial.begin(115200);
    Serial1.begin(host_baud, SERIAL_8N1, WIFI_RX, WIFI_TX);
    Serial1.setPins(-1, -1, WIFI_CTS, WIFI_RTS);
    Serial1.setHwFlowCtrlMode(UART_HW_FLOWCTRL_CTS_RTS, 64);
}

void loop() {
    while (Serial1.available()) {
        const int ch = Serial1.read();
        if (ch == '\r') continue;
        if (ch == '\n') {
            command[length] = '\0';
            if (discard_line) Serial1.println("ERR COMMAND_TOO_LONG");
            else if (length) dispatch();
            discard_line = false;
            length = 0;
        } else if (!discard_line && length + 1 < sizeof(command)) {
            command[length++] = static_cast<char>(ch);
        } else {
            discard_line = true;
        }
    }
    delay(1);
}
