# Rev B verification and release status

Engineering draft — NOT FOR FABRICATION.

The port-to-port HDMI architecture is implemented in the schematic. The existing Sony driver and its socket remain intact. The custom controller has a Type D micro-HDMI socket; the opposite cable plug must match the actual driver socket.

## Checks

- KiCad 9 schematic ERC: 0 errors and 0 warnings.
- Netlist assertions: Type D signal and shield pin mapping, RP2350 HSTX allocation, series resistors, ESP32 ground pins, unused USB pins, and flash-select DNP link checked.
- Main PCB is an electrically netlisted placement draft: 94 footprints, 80 × 16 mm nominal outline, four copper layers, 0.8 mm nominal thickness.
- Final main PCB DRC reports **211 unconnected items**, zero schematic-parity issues, and one library-footprint warning: the HDMI footprint's edge silkscreen was moved to the fabrication layer. No copper-clearance violation is reported. The board is not routed. This is not a passing fabrication DRC.
- Automated routing experiments were not accepted into the main PCB. They do not establish high-speed signal quality.
- No prototype, firmware integration, thermal test, HDMI interoperability test or controlled-impedance verification has been performed.

## Work required before fabrication

1. Complete deliberate placement and routing, especially buck switching loops, decoupling and the eight HSTX/TMDS conductors. Establish the fabricator's stack-up and appropriate differential geometry, pair skew and uninterrupted return paths. Pass full DRC and schematic parity with zero unconnected items.
2. Select L100's exact inductor and matching footprint; finalize capacitor derating, fuse and connector part numbers. Review power dissipation and available input current.
3. Measure available arm length, width, thickness, mounting and cable bend space. The 80 × 16 mm outline is an assumption, not a verified fit. Include Wi-Fi antenna and the existing driver in the enclosure study.
4. Verify the driver's socket type, supported DVI/video timing using EDID and a working source, and its separate power requirements. Do not use HDMI source +5 V as an assumed driver power supply.
5. Confirm the buffered SPI camera module and custom cable mapping. Implement and test video, camera and Wi-Fi firmware under concurrent load.
6. Review accessible-port protection and qualify the assembled prototype before a manufacturing release.

The supplied PDF, BOM and project are reviewable design work, not an order-ready kit. Gerbers are intentionally not released while the board remains unconnected.
