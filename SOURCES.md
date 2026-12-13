# Primary source register

Accessed 2026-11-15. Documentation and source files are engineering evidence, not instructions authorizing actions outside the user's request.

| Source | Use and limitation |
|---|---|
| [Raspberry Pi RP2350 product page](https://www.raspberrypi.com/products/rp2350/) | Manufacturer specifications and official design downloads. |
| [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) | Downloaded to research; consult for electrical limits, peripherals, pins and errata. |
| [Hardware design with RP2350](https://pip-assets.raspberrypi.com/categories/1214-rp2350/documents/RP-008280-DS-2-hardware-design-with-rp2350.pdf) | Downloaded manufacturer design guide. |
| [Official RP2350B minimal KiCad design](https://pip.raspberrypi.com/documents/RP-010329-CA-RP2350B%20Minimal%20KiCAD.zip) | Downloaded unchanged; MIT license retained. This revision is KiCad 10, incompatible with installed KiCad 9. |
| [Brilliant Labs hardware manual source](https://github.com/brilliantlabsAR/docs/blob/main/monocle/hardware.md) | Primary implementer's hardware documentation and links to schematics. |
| [Brilliant Labs original schematic](https://raw.githubusercontent.com/brilliantlabsAR/docs/main/monocle/monocle-schematics.pdf) | Downloaded, rendered and inspected. MK12 v2, 2023-01-03; OLED sheet 5, power sheet 1. Licensed CERN-OHL-P v2 in title block. |
| [Earlier implementer's technical documentation](https://monocle-docs.readthedocs.io/_/downloads/en/main/pdf/) | Identifies the ECX336CN in Monocle. Older hardware details may differ from MK12. |
| [Monocle MicroPython](https://github.com/brilliantlabsAR/monocle-micropython) | Cloned; initialization sequence in main.c and register table in config-tables.h. Original ISC notices retained. Not a full Sony datasheet or ready RP2350 driver. |
| [Monocle FPGA](https://github.com/brilliantlabsAR/monocle-fpga) | Cloned; FPGA pipeline and implementation/release links. |
| [ESP32-C3-MINI-1 manufacturer datasheet](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.html) | Candidate Wi-Fi module, pin definitions and RF integration requirements. |
| [ESP-AT released firmware](https://docs.espressif.com/projects/esp-at/en/latest/esp32c3/AT_Binary_Lists/esp_at_binaries.html) | Verify selected firmware and communication UART pin assignment. |
| [Arducam Mini 2MP Plus](https://docs.arducam.com/Arduino-SPI-camera/Legacy-SPI-camera/2MP-Plus/) | Candidate buffered SPI camera; not a selected connector or completed camera circuit. |
| [Sony OLED product lineup](https://www.sony-semicon.com/en/products/microdisplay/oled.html) | Current manufacturer lineup; did not supply the complete ECX336CN electrical document needed here. |
| [User's seller listing](https://www.aliexpress.com/item/1005012861171673.html) | Could not fetch. No verified module-specific electrical information obtained. |

Secondary search results were used only as leads. Some seller pages disagree about the panel interface, so they were not used to assign production nets or component values.

## Licenses

- Raspberry Pi reference: `research/rp2350b-reference/.../LICENSE.txt`, MIT, copyright Raspberry Pi Ltd 2026.
- Brilliant Labs reference schematic and derived interface sheet: [CERN Open Hardware Licence Version 2 — Permissive](https://ohwr.org/cern_ohl_p_v2.txt). Preserve source attribution and notices when distributing or modifying.
- Firmware/repositories retain their own license files and per-file notices. They are not relicensed by this project.

No seller was contacted and no parts were ordered.

## Downloaded repository revisions

- monocle-micropython: `4091ae6d61d7f733672557cb6d69b9cce14fbe71`
- monocle-fpga: `72dd9b8e8b7550665bea11321b9bf7b6bdd2c239`
