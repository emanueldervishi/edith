# EDITH build journal

**Time spent:** 10 hours

This total covers the whole project across all milestones below.

![EDITH Rev C PCB preview showing the micro-HDMI port on the left and ESP32-S3 footprint on the right](rev-c/EDITH-Rev-C.png)

*KiCad render of the partially routed Rev C board. The RP2350A and ESP32-S3 appear as bare pads because their 3D models are missing.*

EDITH is a wearable glasses prototype with an RP2350A display controller, an ESP32-S3 camera and wireless coprocessor, and an existing Sony ECX336CN HDMI driver. This journal records what changed, what evidence exists, and what still needs a bench test.

| Date | Work | Evidence |
|---|---|---|
| 2026-11-15 | Investigated direct Sony panel drive. Switched to the existing HDMI driver because its input was a better defined integration point. Drafted Rev B in KiCad and tried placement and routing. | [Rev B status](rev-b/STATUS.md) |
| Before Rev C | Saved the design and review notes in the first Git checkpoint, `7b83749`. The review found that package pin numbers were reported as GPIO numbers. The existing schematic already used GPIO12â€“19. | [HSTX correction](rev-b/CORRECTIONS.md) |
| 2026-12-12 | Started Rev C on its own branch. Added the S3, OV5640 connector and rails, battery charging and power path, speaker, microphone, IMU and a user button. Generated the schematic, refreshed placement, and added firmware and a parametric glasses model. | [Hardware guide](rev-c/README.md), [firmware](firmware/README.md), [mechanical model](mechanical/README.md) |
| 2026-12-12 | The project owner reported Hack Club funding approval. Added this journal, a repository index and a test plan. | [Repository index](README.md), [test plan](tests/README.md) |
| 2026-12-12 | Built both bring-up targets, ran the three source tests and rendered the OpenSCAD frame, trays and lids. Rev C ERC passed. Its placement DRC remains open with 375 unrouted items and nine placement violations. | [Firmware build instructions](firmware/README.md), [CAD preview](mechanical/assembly-preview.png), [ERC](rev-c/erc.txt), [DRC](rev-c/drc.txt) |
| 2026-12-12 | Revised the placement near the camera and power stages. Routed the four switch-to-inductor connections, tested four- and six-layer routing options, and retained the four-layer partial layout. Ground stitching and pours reduced the open connections to 87. | [Current PCB](rev-c/kicad/edith-hdmi.kicad_pcb), [DRC](rev-c/drc.txt), [copper review](rev-c/route-review.txt) |
| 2026-12-12 | Routed another pass from the improved four-layer layout. Fixed two narrow HDMI supply segments and two ground-pad connections to the outer pour. KiCad reports 63 opens, zero geometric errors and three warnings. | [Current PCB](rev-c/kicad/edith-hdmi.kicad_pcb), [DRC](rev-c/drc.txt) |
| 2026-12-13 | Tested local routing against KiCad's open-item reports, stitched isolated ground copper and rerouted the last open RP2350 core-rail pin. Retained the four-layer layout with 45 opens and zero geometric errors. | [Current PCB](rev-c/kicad/edith-hdmi.kicad_pcb), [DRC](rev-c/drc.txt) |
| 2026-12-14 | Kept the 90 Ã— 18 mm outline and switched the routing draft to six layers. Added fine-pitch flash escape vias and closed the flash, crystal and camera core supply nets. KiCad reports 34 opens, zero geometric errors and eight warnings. Filled and capped vias and the exact controlled-impedance stack still need vendor confirmation. | [Current PCB](rev-c/kicad/edith-hdmi.kicad_pcb), [DRC](rev-c/drc.txt) |

The dates above mark milestones. Individual session times were not tracked separately.

| Milestone | Done when | State |
|---|---|---|
| Electrical draft | ERC passes and netlist matches the documented hardware mapping | ERC and source checks pass. Placement DRC remains open. |
| Fit and parts | Driver, camera, battery, speaker and antenna measured. Print the enclosure with dummy hardware and check access and cable bends. | CAD uses placeholders |
| Bench compatibility | Known-good HDMI source drives the Sony board. S3 captures JPEG from the selected OV5640. Confirm pack polarity, NTC and load budget. | Hardware tests pending |
| PCB layout | Place the exact parts and route following the agreed stack-up. Verify return paths, regulator loops, controlled impedance, and DRC. | Six-layer draft, 34 open connections |
| Prototype bring-up | Check rails with a current-limited supply. Flash both processors and exercise video, capture, radio, IMU, audio and controls. Measure power and heat. | Pending |

For a new journal entry, record the date, actual time spent if tracked, changes, evidence such as a commit or test log, and the next unresolved question.
