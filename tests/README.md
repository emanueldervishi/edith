# EDITH verification

Run the source checks from the repository root.

```powershell
python -m unittest discover -s tests -v
```

These checks compare the S3 firmware pin constants with the schematic map, trace each HSTX lane through its resistor to the Type D connector, and compare CAD and PCB envelopes. The KiCad [ERC](../rev-c/erc.txt) and [placement DRC](../rev-c/drc.txt) cover separate rules. An open placement cannot demonstrate signal integrity or prove hardware function.

| Order | Bench check | Pass evidence |
|---|---|---|
| 1 | Power OEM driver independently and establish supported modes with a known HDMI source and selected ribbon. | Verified plug types, driver voltage/current, EDID and stable image at the chosen mode. |
| 2 | Verify connector polarity, current limit, open/shorted NTC behavior, rail sequencing and brownout with a battery simulator. | Recorded 3.3 V, HDMI 5 V, camera 2.8 V and 1.3 V under idle and burst load. |
| 3 | Program RP2350 over USB/SWD and S3 over the ROM UART. Send `PING` and read the reply. | Repeatable boot and recovery on both CPUs and a clean bidirectional UART exchange. |
| 4 | Capture OV5640 test frames, then test while Wi-Fi and BLE are active. | Repeatable decodable JPEGs and no brownouts at the actual cable length. |
| 5 | Exercise the IMU, I²S microphone, speaker and switch. | Read device ID, inspect audio, and measure temperature and peak current at the intended volume. |
| 6 | Test the printed mockup with measured parts and dummy battery mass. | Lids seat, HDMI and camera flex clear the hinge, antenna lead is relaxed, and optics align. |

Log physical results in the [journal](../JOURNAL.md) with measured values and firmware revision. All physical checks are pending until hardware is available.
