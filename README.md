# EDITH smart glasses

EDITH Rev C is a smart glasses prototype. An RP2350A sends video over micro-HDMI to the Sony ECX336CN driver. An ESP32-S3 handles the OV5640 camera, Wi-Fi and Bluetooth LE. The six-layer board still has 34 open connections.

![EDITH Rev C PCB with the micro-HDMI port on the left and ESP32-S3 footprint on the right](rev-c/EDITH-Rev-C.png)

*KiCad preview of the partially routed board. The RP2350A and ESP32-S3 appear as bare pads because their 3D models are missing.*

Start with the [journal](JOURNAL.md) and [Rev C hardware guide](rev-c/README.md).

| Looking for | Open |
|---|---|
| Build diary, timeline and milestones | [JOURNAL.md](JOURNAL.md) |
| KiCad schematic and placement | [EDITH Rev C project](rev-c/kicad/edith-hdmi.kicad_pro) |
| Hardware decisions, sources and pin maps | [Rev C guide](rev-c/README.md) |
| RP2350 and ESP32-S3 firmware | [Firmware instructions](firmware/README.md) |
| Glasses frame and electronics tray | [Mechanical model](mechanical/README.md) |
| Bench and design verification | [Test plan](tests/README.md) |
| Previous HDMI draft | [Rev B](rev-b/README.md) |

The material below describes the archived direct-Sony reference study. EDITH Rev C uses the existing Sony HDMI driver.

# Edith: RP2350 glasses controller research and KiCad starter

**Status: incomplete engineering starter, not a functional PCB or fabrication release.**

The requested end product is one custom board containing the RP2350, Wi-Fi, camera connection and the electronics needed to drive the glasses through their ribbon, with no external HDMI driver board. This package does not yet implement that complete circuit. The exact glasses ribbon and operating requirements are not verified.

## Files to open

- `kicad/edith-display-reference.kicad_pro`: KiCad 9 project containing the reference OLED connector and its bypass/storage capacitors.
- `kicad/edith-display-reference.pdf`: readable export of that schematic.
- `kicad/edith-area-study.kicad_pcb`: **area study only**, with labeled regions on a provisional 85 × 55 mm four-layer outline. There are no footprints, nets or tracks. This is not the finished board.
- `research/monocle-schematics.pdf`: original Brilliant Labs five-sheet circuit reference. Sheet 5 is the OLED interface; sheet 1 includes the power circuitry.
- `research/monocle-reference-pinout-NOT-glasses.csv`: transcription of the reference connector, not authorization to connect the purchased glasses.
- `research/rp2350b-reference/`: original Raspberry Pi RP2350B minimal design, PCB, schematic, BOM, PDF and MIT license. **The downloaded revision uses KiCad 10; installed KiCad 9 cannot open it.** It is preserved unchanged as reference material, not represented as our finished design.
- `research/rp2350-datasheet.pdf` and `research/hardware-design-with-rp2350.pdf`: primary Raspberry Pi documentation.
- `research/monocle-micropython/config-tables.h`: reference display register configuration, with its original license.
- `research/monocle-micropython/tools/oled-configuration-tables.xlsx`: additional reference configuration information.
- `research/monocle-fpga/`: upstream graphics/camera project and links to implementation releases. The clone is not a complete RP2350 display driver.
- `DESIGN.md`: proposed architecture, resource budget, unresolved decisions and bring-up requirements.
- `SOURCES.md`: source links and attribution.

## What the research establishes

Brilliant Labs published an ECX336CN-based design. Its reference schematic uses 16 parallel video signals, MCLK, XHD, XVD, reset and SPI configuration. It also shows 1.8 V and 10 V display supplies and a 51-position Molex 504070-5191 connector. This supports an architecture with the required drive electronics on the custom board, without HDMI in the signal path.

It does **not** establish that the AliExpress optical module exposes the same connector or pin ordering. The Sony panel designation alone is insufficient: an optical module may incorporate a different flex, adapter or components. The full Sony ECX336CN electrical datasheet was not obtained. Do not substitute documentation for ECX336AF/BF or other variants.

## Required information from the seller

Product: https://www.aliexpress.com/item/1005012861171673.html

Please supply the following for the exact purchased variant:

1. Optical engine model and revision, and confirmation of the installed Sony panel variant.
2. Module-side ribbon pinout, with pin-1 orientation shown on a drawing/photo.
3. Contact count, pitch, flex thickness, exposed-contact side and mating connector part number.
4. Module electrical schematic, including any capacitors, regulators or level shifters already on its flex.
5. Complete ECX336CN electrical datasheet: supported video formats, timing, clock limits, logic thresholds, current requirements and power-on/off sequence.
6. Initialization/register table for this optical engine, including brightness/calibration requirements.
7. Mechanical drawing and flex length/bend requirements.

The listing could not be fetched through the web tool. No seller documents were inferred from its URL or the attached marketing image.

User choices still needed: board envelope/mounting (glasses arm versus external board), camera model or acceptable camera dimensions, power source/battery specification, and whether the camera is for snapshots or continuous live view.

## Verification performed

KiCad 9.0.6 parsed the new schematic, exported PDF/SVG and a netlist, and parsed/saved the area-study board. The schematic was visually inspected. ERC reports **23 dangling labels** for the video/control connections whose controller circuitry is absent. Those errors are retained and not waived. Passive reference symbols do not prove correct supply drive, sequencing or signal direction. No routed-board DRC, signal-integrity validation, power-budget verification, firmware test or hardware test has passed.

No Gerbers, assembly purchase list or fabrication files are released. Do not order the area study or connect a display based on this package.

## Attribution and reproduction

The OLED reference transcription is derived from Brilliant Labs MK12 v2, dated 2023-01-03, sheet 5, licensed CERN-OHL-P v2. Original reference names C82–C94 are renumbered C1–C13 in the new sheet; the two original DNI calibration resistors are omitted. Upstream source PDF is retained. See SOURCES.md for the license link and additional source licenses.

`make_starter.py` regenerates the interface schematic and pin-map CSV using Python plus `sexpdata`. `make_floorplan.py` uses KiCad's bundled Python/pcbnew to generate the non-electrical floorplan. Regeneration intentionally replaces those generated files.
