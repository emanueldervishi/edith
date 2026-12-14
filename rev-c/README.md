# EDITH Rev C hardware

Open [the KiCad project](kicad/edith-hdmi.kicad_pro). The Rev C schematic and PCB share 133 footprints/components and 148 exported nets. The current routing draft uses six copper layers and keeps the provisional 90 × 18 × 0.8 mm envelope. The last four-layer layout is preserved in Git at `69026ed`. Check the outline against the physical frame and parts.

| Circuit | Installed in the schematic |
|---|---|
| Main controller | U1 RP2350A, 16 MB flash, crystal, USB and SWD pads, boot and reset buttons. |
| Display | J102 micro-HDMI Type D, R110–R117 series resistors, ESD arrays, DDC translation, HPD divider and fused 5 V. A short HDMI cable joins J102 to the original driver. |
| Wireless and camera CPU | U101 ESP32-S3-MINI-1U-N4R2, 4 MB flash, 2 MB PSRAM, RC enable, bootstrap and ROM UART pads. The footprint is KiCad's shared ESP32-S2-MINI-1U land pattern. External antenna and coax are separate. |
| Camera | Seeed SKU 114993115 OV5640 and J101 JUSHUO AFC01-S24FCC-00, bottom-contact 24 pin, 0.5 mm pitch. U106/107 generate 2.8 V I/O and 1.3 V core. FB100 feeds analog 2.8 V, D100 feeds the AF domain, and U108 translates XCLK to the camera rail. |
| Power | J100 regulated 5 V, U104 BQ24074 power-path charger, J103 protected 4.2 V single-cell pack with 10 kΩ thermistor, SW100 converter enable. U100 and U105 generate 3.3 V and HDMI 5 V. |
| Peripherals | MIC100 ICS-43434 and U109 MAX98357A on the shared RP2350 I²S clocks. J104 takes a floating 8 Ω speaker. U110 LSM6DS3TR-C uses I²C address 0x6A. SW101 is an active-low user key. |

The charge setting is approximately 201 mA typical (890 AΩ divided by 4.42 kΩ). Match it to the actual protected battery pack and verify its allowable charge rate and thermistor curve. The charger's 500 mA input mode shares current with the system. Charge time, simultaneous audio/radio current, converter transient margin and runtime need measurements. As an initial allocation, 0.5 A for the S3 supply, 0.15 A for the RP2350 and 0.15 A for camera and logic total 0.8 A at 3.3 V. At 3.0 V battery and assumed 85% conversion efficiency this alone is about 1.04 A from the pack, before HDMI or audio. This is a design allocation, not measured consumption or a battery recommendation. The HDM​I source output does not include a supply allocation for the OEM driver.

| RP2350A GPIO | Function |
|---|---|
| 0, 1, 2, 3 | UART0 TX, RX, CTS, RTS respectively |
| 4, 5 | Display DDC SDA/SCL |
| 6, 7, 8 | IMU SDA/SCL/INT1 |
| 9 | User switch |
| 10, 11, 21, 24, 25 | I²S BCLK, WS, mic data in, amp data out, amp enable |
| 12/13, 14/15, 16/17, 18/19 | HSTX D0, clock, D2, D1 differential pairs, positive first |
| 20, 22, 23 | HDMI HPD, S3 EN and S3 GPIO0 boot control |
| 26–29 | ADC test pads |

The S3 uses GPIO33/34 for host RX/TX, GPIO1/2 for RTS/CTS, and GPIO43/44 for ROM TX/RX. Camera byte bits 0–7 use S3 GPIO15, 17, 18, 16, 14, 12, 11 and 48. Camera timing is XCLK GPIO10, PCLK GPIO13, VSYNC GPIO38 and HREF GPIO47. SCCB uses GPIO40 SDA and GPIO39 SCL. The [full S3 GPIO map](esp32-gpio-map.json) and [RP2350 GPIO map](gpio-map.json) are in the repository.

The schematic passes [ERC](erc.txt), and the source checks trace all eight intended video outputs through their resistors to HDMI. The current PCB is a partial route. Its [routing DRC](drc.txt) reports 34 unconnected items, zero schematic parity issues, zero geometric errors and eight warnings. The RP2350 flash and crystal networks and the camera core supply have no remaining opens in that report. J101 and the camera LDO footprints came from distributor CAD. Check both against the manufacturer land patterns before releasing placement.

The camera connector faces the board edge with pads toward the interior. The four buck-boost inductor connections use locked 0.25 mm top-layer traces. In1 and In4 are ground reference planes. In2 and In3 carry signals. The main charger, battery and supply nets have wider nominal routing classes. The draft keeps 0.127 mm copper clearance and a 0.11 mm escape-trace floor. The new fine-pitch breakout uses through vias down to 0.30 mm land diameter with a 0.15 mm drill. Vias placed in solder pads require filled and copper-capped processing. KiCad geometry checks do not verify that process or the vendor's final stack-up. Confirm the 0.8 mm six-layer controlled-impedance stack and filled-via tolerances before ordering. [JLCPCB rigid PCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities), [six-layer service](https://jlcpcb.com/6-layer-pcb/), [impedance calculator](https://jlcpcb.com/pcb-impedance-calculator/).

Open items before routing release:

- Check the 0.129 mm camera LDO pad gaps against the manufacturer drawing. Confirm regulator inductors, capacitors, fuse behavior and loaded rail margins.
- Measure glasses arm, driver, charge access, speaker, camera flex and 50 Ω external antenna installation. The radio body is smaller than the board width, but the antenna position and enclosure clearance are still unresolved.
- Bench test the exact Seeed OV5640 and connector orientation. Check AF current, 2.8 V camera logic margins and cable timing. The setup follows Seeed's direct DVP receive wiring.
- Identify the original HDMI driver socket, independent power requirements and supported DVI timing before committing the display path.
- Resolve all 34 remaining connections, including HDMI video, DDC, HPD, processor debug, radio control, IMU and ground. The HSTX/TMDS paths need pair routing and impedance verification. See [the copper review](route-review.txt) for segment totals and layers. Review the routed flash and crystal paths for length and return quality, and check both converters' power loops and heat before prototype bring-up.

Sources: [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf), [Raspberry Pi HSTX example](https://github.com/raspberrypi/pico-examples/blob/master/hstx/dvi_out_hstx_encoder/dvi_out_hstx_encoder.c), [ESP32-S3-MINI datasheet](https://documentation.espressif.com/esp32-s3-mini-1_mini-1u_datasheet_en.pdf), [Seeed camera](https://www.seeedstudio.com/OV5640-Camera-for-XIAO-ESP32S3-Sense-With-Heat-Sink-p-5739.html), [Seeed reference schematic](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/XIAO_ESP32S3_ExpBoard_v1.0_SCH.pdf), [J101 footprint source](https://www.lcsc.com/product-detail/C262276.html), [SGM2036](https://www.sg-micro.com/product/SGM2036), [BQ24074](https://www.ti.com/product/BQ24074), [TPS63001/TPS63002](https://www.ti.com/lit/ds/symlink/tps63001.pdf).

The source generators rebuild the schematic and initial placement. Use them on a separate copy or branch. `rev-b/place_board.py --rev-c` replaces the current PCB and removes the routing. The checked-in `route_exchange.py`, `close_local_gaps.py`, `reject_bad_copper.py`, and `route_review.py` operate with KiCad's bundled Python and document the trial and validation workflow.

For local gap searches, build `gap_search.cpp` with a C++17 compiler and run `route_open_connections.py` with KiCad's Python, a scratch PCB, its KiCad JSON DRC report and the solver binary. Refill and rerun DRC after importing proposals. The search treats route widths and clearances as geometric constraints. It does not tune high-speed pairs or validate current capacity.
