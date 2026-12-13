# Edith Rev B — port-to-port HDMI design

This is the current design. The existing HDMI-to-Sony driver board stays intact, including its HDMI socket and its Sony ribbon. A short **HDMI-rated ribbon cable assembly** connects our board's micro-HDMI socket to that existing socket. There is no replacement-socket interposer and no direct Sony-panel connection on our PCB.

**Engineering draft, not a fabrication release.** The schematic is implemented and electrically checked. Physical placement and routing are development artifacts. No hardware has been built or tested, and no cable/driver combination has been verified.

## Open these files

- `kicad/edith-hdmi.kicad_pro` — current KiCad 9 project.
- `kicad/edith-hdmi.kicad_sch` — implemented circuit, based on the official RP2350A core plus the new peripherals.
- `kicad/edith-hdmi.kicad_pcb` — current PCB placement; see `STATUS.md` for routing state.
- `edith-hdmi-schematic.pdf` — schematic export.
- `BOM-DRAFT.csv` — component values, footprints and DNP state. **Not an order list**: some exact part numbers and ratings remain unresolved.
- `gpio-map.json` — RP2350 GPIO assignment.
- `kicad/erc.txt` — electrical-rule check result.
- `STATUS.md` — verification result and remaining work.
- `SOURCES.md` — reference sources and licenses.

## Implemented circuit

| Function | Implementation |
|---|---|
| Processor | RP2350A, 7 × 7 mm QFN, with the manufacturer's core regulator/decoupling circuit |
| Boot storage | W25Q128JVSIQ, 16 MB flash; BOOT and RUN buttons |
| Clock | 12 MHz crystal and reference loading network |
| Video | GPIO12–19 HSTX, eight 270 Ω series resistors, micro-HDMI Type D connector |
| Connector | Molex 46765-1001 candidate and matching KiCad family footprint; procurement drawing check still required |
| Video protection | Two TPD4E05U06 low-capacitance arrays for the eight TMDS conductors |
| Display detection | DDC level translation, HPD resistor divider and fused HDMI source +5 V |
| Wi-Fi | ESP32-C3-WROOM-02U-N4 candidate, external antenna, UART flow control, boot/reset access |
| Camera | Eight-pin JST-SH custom interface for a **buffered SPI camera module**; SPI and I2C are separate from the video pins |
| Power | External regulated 5 V → AP63203 fixed 3.3 V buck circuit; RP2350's own core converter remains on board |
| Debug | USB D+/D−, SWD, RUN, coprocessor UART, boot and power test pads |

A narrower RP2350A is sufficient because the HDMI approach uses eight video GPIO instead of the original proposed wide parallel Sony bus. The direct-Sony 1.8 V/10 V circuitry from Rev A is no longer part of our controller.

## Physical assumptions

- Nominal main-board outline: **80 × 16 mm**, four copper layers, provisional 0.8 mm PCB thickness.
- Two-sided assembly. This is not a claim that the complete assembly is only 0.8 mm thick: Wi-Fi shield, underside components, connector, antenna plug and cable bend need additional room.
- The Wi-Fi module's 18 mm side runs along the arm; its 14.3 mm side runs across the board. External antenna placement is still required.
- The existing Sony driver board needs its own space. Its pictured dimensions were not estimated from an unscaled image.
- The driver-end connector is **unconfirmed**. A Type D source can use a proper cable to Type D, Type C (mini-HDMI), or Type A as required. These connector pin numbers are different; use a complete HDMI assembly, not a straight-through generic FFC.
- No Li-ion charger, battery protection or battery boost circuit has been assumed. The current power input is regulated 5 V, not a raw cell.

## HDMI behavior and limits

The initial video implementation follows Raspberry Pi's **DVI-over-HSTX** example. An HDMI-shaped connector does not make this a complete HDMI transmitter: audio, HDCP, CEC, ARC and HDMI Ethernet are not implemented. The receiver must accept DVI video at the selected timing. Test this on the original driver board before committing to production.

Use EDID and a known-good HDMI source to establish the receiver's input modes. The OLED's 640 × 400 resolution does not establish the HDMI input resolution or whether the driver scales a 640 × 480 image. The upstream HSTX example is a useful starting point, not finished firmware for these glasses.

For a 640 × 480 RGB332 framebuffer, storage is 307,200 bytes. RP2350 has 532,480 bytes of SRAM, leaving 225,280 bytes before stacks, code data, camera buffers and other allocations. Double buffering at that format would exceed internal SRAM. Start with a single framebuffer and bounded camera transfers, then measure video continuity under Wi-Fi/camera load.

HDMI's source +5 V is fused separately at a provisional 100 mA. **It is not a supply specification for the complete Sony driver board.** Determine whether the driver needs a separate input, its voltage and its current before adding a shared power connection. No driver-board power pad is inferred from the photo.

## Camera cable pinout

J101 uses a project-specific cable mapping:

| Pin | Signal |
|---|---|
| 1 | 3.3 V |
| 2 | Ground |
| 3 | SPI clock |
| 4 | SPI MOSI |
| 5 | SPI MISO |
| 6 | Camera chip-select |
| 7 | I2C SDA |
| 8 | I2C SCL |

The candidate is an Arducam **buffered SPI** module. This is not a Raspberry Pi CSI camera connector and not a bare OV2640 interface. Confirm the selected module's voltage, cable and pin mapping before plugging anything in. A small camera board or flex may require a later mechanical revision.

## Power and manufacturing decisions still open

The buck IC has a 2 A rating, but the draft input fuse is 1 A and the slim assembly has not been thermally characterized. Do not interpret the IC rating as the delivered board's continuous-current capability. Select and verify the exact L100 inductor: the current value is 3.9 µH with a saturation-current target of at least 3.5 A; its current footprint is provisional. Choose capacitor dielectrics/voltage ratings with DC-bias derating, and finalize the fuses and connectors.

The physical draft uses 0.15 mm ordinary track/clearance targets, 0.50/0.25 mm routing vias, and includes the Wi-Fi footprint's 0.20 mm thermal holes. These require a fabricator capability check. The 0.8 mm stack-up and differential geometry must be finalized together for the HDMI path. Copper continuity and a zero-error schematic ERC do not establish controlled impedance or high-speed performance.

## Reproduction

1. `convert_core.py` converts the downloaded core reference's schematic syntax to KiCad 9. It preserves the original reference separately.
2. `build_design.py` builds the revised schematic and local symbol/footprint libraries.
3. Export a netlist with `kicad-cli sch export netlist`.
4. `export_and_check.py` checks the Type D pin map, HSTX mapping, resistor isolation, Wi-Fi ground/unused USB pins and flash chip-select DNP state, then exports the PCB netlist and draft BOM.
5. `place_board.py` uses KiCad's bundled Python to generate the board placement. **Running it replaces the generated PCB and discards any later routing.** Keep routed versions separate.

No production firmware, Gerbers or assembly order is released with this revision.
