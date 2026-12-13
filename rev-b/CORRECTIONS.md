# Correction to the technical report and redesign hold

The previous report incorrectly called RP2350A package pin numbers GPIO numbers. The existing gpio-map.json assigns HSTX to GPIO12–19. No GPIO31 is used for video.

| Signal | GPIO | RP2350A package pin | Micro-HDMI Type D pin |
|---|---:|---:|---:|
| D0+ | 12 | 16 | 9 |
| D0- | 13 | 17 | 11 |
| Clock+ | 14 | 18 | 12 |
| Clock- | 15 | 19 | 14 |
| D2+ | 16 | 27 | 3 |
| D2- | 17 | 28 | 5 |
| D1+ | 18 | 29 | 6 |
| D1- | 19 | 31 | 8 |

Each signal passes through its series resistor. This matches the Raspberry Pi pico-examples hstx/dvi_out_hstx_encoder example's GPIO assignment and lane_to_output_bit = {0, 6, 4}. The report was wrong; remapping the schematic to those package numbers as GPIO numbers would introduce a fault.

Sources: https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf and https://github.com/raspberrypi/pico-examples/blob/master/hstx/dvi_out_hstx_encoder/dvi_out_hstx_encoder.c

The requested ESP32-S3, native DVP OV5640, rechargeable battery, audio, IMU and user controls are NOT implemented in Rev B. Its old ERC pass does not validate these additions. Rev B remains 94 footprints and 90 nets; it must not be presented as the requested revised hardware.

ESP32-S3-WROOM-1U is 18 x 19.2 x 3.2 mm according to Espressif's module datasheet, so it cannot fit entirely inside the existing 16 mm board width in either orientation. Actual enclosure space must determine whether to widen the board or use a smaller module/SiP implementation. No frame measurements are available.

Espressif's esp32-camera driver supports OV5640. A parallel DVP module is a viable candidate architecture, but no exact miniature module and mating FPC contact orientation have yet been qualified. MIPI modules are not interchangeable.

The previous placement-report.json is stale relative to the latest PCB placement and must not be used as proof of current overlaps. The prior report's claims of specific current overlaps were therefore not established. Manufacturing remains on hold; no final routing or manufacturing outputs are authorized by this correction.
