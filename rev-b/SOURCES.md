# Rev B sources

1. [Raspberry Pi RP2350 product and design resources](https://www.raspberrypi.com/products/rp2350/).
2. [Official RP2350A minimal KiCad reference](https://pip.raspberrypi.com/documents/RP-010328-CA-RP2350A%20Minimal%20KiCAD.zip), downloaded unchanged under `research/rp2350a-reference`. Its MIT license is retained. The revised core is derived from this circuit; the bulk USB connector, breakout headers and linear 3.3 V regulator were removed.
3. [Official Raspberry Pi HSTX DVI example](https://github.com/raspberrypi/pico-examples/blob/master/hstx/dvi_out_hstx_encoder/dvi_out_hstx_encoder.c). GPIO12–19 assignment and 270 Ω resistor approach. A reference copy is in `research`; it has not been built or validated for this driver board.
4. [Pico DVI Sock](https://github.com/Wren6991/Pico-DVI-Sock), the hardware reference linked by the official example. It is a DVI output arrangement, not a guarantee of compatibility with every HDMI receiver.
5. [Molex 46765 connector series](https://www.molex.com/en-us/products/series-chart/46765). Micro-HDMI Type D receptacle candidate. The final part drawing must be checked against the footprint and selected assembly height.
6. [ESP32-C3-WROOM-02/02U datasheet](https://documentation.espressif.com/esp32-c3-wroom-02_datasheet_en.pdf), downloaded under `research`. Ground pins are 9 and 19; pins 13 and 14 are USB GPIO18/19 and are intentionally unconnected.
7. [ESP-AT binary/UART guidance](https://docs.espressif.com/projects/esp-at/en/latest/esp32c3/AT_Binary_Lists/esp_at_binaries.html). Firmware configuration must match the selected module, flash and communication pins.
8. [AP63203 manufacturer datasheet](https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf), downloaded under `research`. Fixed 3.3 V buck circuit, bootstrap capacitor and recommended LC starting values. Exact inductor procurement is still open.
9. [TPD4E05U06 manufacturer datasheet](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf), downloaded under `research`; low-capacitance TMDS ESD arrays.
10. [Arducam buffered SPI camera](https://docs.arducam.com/Arduino-SPI-camera/Legacy-SPI-camera/2MP-Plus/), candidate only.
11. [KiCad libraries license](https://www.kicad.org/libraries/license/). Standard library symbols and footprints are distributed under CC-BY-SA with the KiCad exception. Local copies retain the upstream geometry; the switch footprint terminal numbering is adapted to the Raspberry Pi reference's four-terminal symbol.
12. [Freerouting releases](https://github.com/freerouting/freerouting/releases) and [CLI documentation](https://github.com/freerouting/freerouting/blob/master/docs/command_line_arguments.md). Local routing trials only; no cloud routing service was used. Analytics were disabled for routing runs.

The user's latest instruction supersedes the earlier port-removal adapter plan. The attached photo is a visual reference, not a verified socket pinout, power specification or scaled mechanical drawing.
