# EDITH firmware bring-up

Two targets are available for Rev C bring-up. The RP2350 generates 640 × 480 color bars using Raspberry Pi's HSTX example and bridges its USB console to the S3. The S3 responds to simple commands and can acquire one QVGA JPEG, perform a local Wi-Fi scan, or advertise over BLE. Frame streaming, audio, motion tracking, the user interface and production power management are still open.

1. Build the S3 sketch with Arduino CLI and Arduino-ESP32 3.3.3:

   ```powershell
   arduino-cli compile --fqbn "esp32:esp32:esp32s3:FlashSize=4M,PSRAM=enabled" firmware/esp32
   ```

   Build verified. Select **QSPI PSRAM** for the N4R2 module. For board bring-up use the 3.3 V ROM UART pads TP100–TP104. Hold GPIO0 low, pulse EN low, then release GPIO0 to enter the loader. Use a common ground and power the board through its power input.

2. Build the RP2350 target with Pico SDK 2.x, TinyUSB, CMake and the Arm toolchain:

   ```powershell
   cmake -S firmware/rp2350 -B firmware/rp2350/build -G Ninja
   cmake --build firmware/rp2350/build
   ```

   Set `PICO_SDK_PATH` to your SDK checkout before configuring. The generated source adapts the checked-in Raspberry Pi example, retaining its upstream notices. The ELF build was verified with SDK 2.2.0 and Arm GCC 14.2. For UF2 output install picotool or allow CMake to fetch and build it. BOOTSEL/USB or SWD can load the output on hardware when available.

3. With both targets running, open the RP2350 USB serial console and send a command ending in LF. `PING` expects `OK EDITH-S3`. `CAM` expects `OK JPEG <bytes>` or a camera error. `WIFI` reports a network count and `BLE` enables test advertising. The S3 does not transmit the JPEG to the RP2350 in this build.

   The RP2350 console handles `~i` for the IMU device ID, `~e` for HDMI EDID with a header and checksum check, and `~b` for the button state. Use a character-mode terminal for these commands to avoid forwarding an extra line ending to the S3.

See the [bench checks](../tests/README.md) before connecting the actual battery, camera or display.
