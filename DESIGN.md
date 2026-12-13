> **Superseded by `rev-b/README.md`: existing HDMI driver retained; no direct Sony interface.**

# Proposed controller architecture — decisions pending verification

## Single-board signal path

RP2350B PIO/DMA video output → direction-controlled 3.3 V to 1.8 V translation → display ribbon.

RP2350B SPI → translated display configuration bus; display SPI return → separate 1.8 V to 3.3 V translation.

RP2350B UART with flow control → ESP32-C3 Wi-Fi module.

RP2350B separate SPI and I2C → buffered SPI camera module (Arducam Mini 2MP Plus is a candidate).

Display supply circuitry, reset control, bypass capacitors and ribbon connector belong on this same PCB. No HDMI connector or external HDMI receiver board is proposed. This is a proposed implementation, not a demonstrated RP2350/ECX336CN combination.

## Why RP2350B

The B variant provides 48 GPIO, compared with 30 on A. Reserving a contiguous 16-bit data group makes a PIO-based implementation easier to explore. SPI configuration is distinct from the continuous parallel video stream; connecting only SPI will not generate images for the reference configuration.

Do not assume a 16-wire display bus accepts RGB565. The exact packing, color space, sync behavior, edge polarities and timing must come from the ECX336CN configuration documentation. Brilliant Labs' original implementation uses an FPGA; its firmware cannot simply be compiled for RP2350.

## Preliminary GPIO reservation, not a schematic net assignment

| GPIO | Proposed purpose |
|---|---|
| 0–15 | 16-bit display data, 3.3 V side of translators |
| 16–18 | Display MCLK / XHD / XVD via translators |
| 19 | Display reset via translator |
| 20–23 | SPI0 RX / display CS / SCK / TX |
| 24–27 | SPI1 RX / camera CS / SCK / TX |
| 28–29 | Camera I2C SDA / SCL |
| 30–33 | Wi-Fi UART TX / RX / CTS / RTS |
| 34 | Wi-Fi enable/reset |
| 35 | Display power request to sequencing circuit |
| 36 | Display translator enable control |
| 37 | Wi-Fi boot control, subject to strap validation |
| 38–47 | Unallocated; decide after power, debug and memory requirements |

The SPI/UART alternate functions and boot-state behavior must be checked against the selected chip revision and actual firmware. QSPI flash, crystal, USB, SWD, RUN, power and ground are additional dedicated connections. No PSRAM pin selection is committed here.

## Resource and throughput budget

These are arithmetic lower bounds, not measured performance:

- 640 × 400 × 2 bytes = 512,000 bytes for one 16-bit framebuffer. RP2350 has 520 KiB (532,480 bytes) SRAM, leaving only 20,480 bytes before code data, stacks and other buffers. This is not a practical full-system allocation.
- Double buffering at 16 bits requires 1,024,000 bytes.
- A 4-bit indexed framebuffer uses 128,000 bytes; two use 256,000 bytes. Palette conversion still has to feed the display's actual supported format and timing.
- At an illustrative 60 Hz, active pixels alone are 15.36 million per second. A 16-bit-per-pixel stream is 30.72 MB/s before blanking. The real MCLK is determined by the panel specification, not this calculation.
- Start feasibility tests with a static indexed framebuffer and generated test patterns. Measure PIO timing and worst-case DMA contention with camera and Wi-Fi traffic running.
- If bandwidth cannot be met, evaluate an on-board FPGA/framebuffer path while retaining RP2350 for application control. Such an FPGA remains on the custom PCB and does not require an external HDMI board. Its need and part number are unresolved.

## Camera

The initial candidate is a buffered SPI camera module for snapshots. This avoids assuming a native MIPI CSI-2 receiver on RP2350. The Arducam Mini 2MP Plus includes an OV2640 and an SPI-facing interface; a bare OV2640 module is not interchangeable with it. Verify its actual header, power and I2C requirements before connecting.

A Raspberry Pi camera ribbon must not be treated as compatible merely because it physically resembles another FPC. If continuous live-view video or a small bare camera is required, camera capture architecture and memory allocation must be reconsidered.

## Wi-Fi

ESP32-C3-MINI-1 is a candidate soldered module, not yet placed or wired. Reserve UART flow control, enable/reset, boot access, local decoupling and an antenna region. Verify the chosen ESP-AT firmware's communication pins: they need not be the default boot-log UART pins. Keep the antenna clear of copper, battery, display metalwork and the user's head as required by the module layout guidance; validate the finished enclosure's RF performance.

## Power and translation

- Start with a current-limited external bench supply while power requirements are established. No battery or charging circuit has been selected.
- RP2350 core regulator, crystal, external flash and decoupling should follow the official hardware guide and applicable silicon revision errata.
- The reference display rails are 1.8 V and 10 V. Their required currents and sequence are unresolved for this module. MAX17291 is a reference boost part, not an approved selection for this board.
- Select direction-controlled translators with suitable edge speed, delay/skew, power-off behavior and output-enable defaults. Reserve 16 video data outputs, three timing outputs, reset and SPI outputs plus SPI return. Do not use an I2C-style MOSFET shifter for the pixel bus.
- Translation must stay disabled until display rails and reset conditions are valid. Prevent back-powering when the display rail is off. Exact timing and discharge requirements must be derived from the panel data.
- Do not drive panel-generated analog reference nodes (VCCP/VCAL/VG255/VGO/VOFS/VREF) as if they were arbitrary power inputs. The source schematic shows their external capacitors; their electrical behavior needs the Sony specification.

## Layout release gates

1. Confirm module connector, pinout, component population and mechanical envelope.
2. Confirm panel video format, timings, initialization and sequencing.
3. Prove RP2350 output timing and memory budget with the chosen camera/Wi-Fi workload.
4. Finish the complete power budget, schematic, part selection and footprint verification.
5. Place and route a real PCB with continuous return paths, short clock/data runs and proper regulator/RF placement. Choose layer stack and trace constraints with the fabricator.
6. Resolve ERC, run DRC, inspect connector orientation and review schematic-to-PCB consistency.
7. Bring up power without the OLED, verify sequencing and translated levels, then connect the optical engine for a low-brightness test pattern under current limiting.

The supplied `.kicad_pcb` is only an area study; none of these release gates is implied by its existence.
