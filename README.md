# Myohm

![Myohm logo](design/myohm/myohm-editable.svg)

Myohm is a bioimpedance measurement platform for research and teaching. It includes an nRF5340/AD5941 board, firmware, a browser lab and mobile apps.

**Research instrument, not a medical device. It has not been assessed against IEC 60601-1; measure people only within an ethics-approved research protocol, on battery power, after reading [Safety](#safety).**

| Component side | Rear silkscreen |
| :---: | :---: |
| ![Component side of the Myohm main board](reports/pcb-top.png) | ![Rear of the Myohm main board with its silkscreen logo](reports/pcb-bottom.png) |

## Start here

- **Try a simulated sweep.** Open the [Myohm workbench](https://lab.santiagofs.com/myohm/), select simulation mode and run a sweep. You can inspect the plots and export a CSV without a board.
- **Measure with a board.** Read [Safety](#safety), then follow the [web lab guide](web/README.md) or set up the [iOS or Android app](mobile/README.md). Start with a known resistor.
- **Work on the design.** Open the [KiCad project](hardware/README.md) or [build the firmware](firmware/nrf5340_zephyr/README.md). The [BLE reference](firmware/nrf5340_zephyr/docs/ble-protocol.md) describes how clients connect and receive measurements.

## Design and bench data

| Resource | Repository |
| --- | --- |
| Main board and electrode strips (75, 100, 150 mm; 50 mm designed) | `hardware/mainboard`, `hardware/electrodes` |
| Firmware, BLE protocol, sweep 4–198 kHz | `firmware/nrf5340_zephyr` |
| Bench tools and [measurements](tools/bench/data/README.md) (data under CC-BY-4.0) | `tools/bench` |
| Sweep analysis and Cole fitting | `tools/analysis/myohm_spectra.py` |

## Interpreting a Cole fit

A Cole fit summarizes how impedance varies with frequency. In the Python output,
check `accepted` before using the fitted parameters. The `failure_reason` field
explains rejected fits. To compare exponents across tools, use Python's
`cole_exponent`, which corresponds to `alpha` in the mobile apps.

## Safety

- The default excitation (800 mV peak-to-peak waveform, excitation-buffer gain 2) gives 1.6 V peak-to-peak behind 1 kΩ: up to 0.57 mA rms into a short circuit, and an output outside the ±607 mV range specified for the AD5941.
- The IEC 60601-1 patient auxiliary current limit for type BF parts (100 µA rms, rising with frequency above 1 kHz) is met by the short-circuit current only above about 5.7 kHz.
- For on-body use, build the firmware with `CONFIG_MYOHM_EXCITATION_MVPP=500` (0.35 mA rms into a short circuit). The default stays at 800 mV because the published bench data were acquired with it.
- Battery charging, leakage and single-fault behavior require physical validation. See the [hardware audit](docs/hardware-audit.md) for battery and protection requirements. Disconnect USB, SWD and bench instruments before connecting a person.
- Contact impedance limits accuracy. Several kilohms at a current electrode degrade the high-frequency phase, and kilohms at a voltage electrode can invalidate the measurement. The firmware's contact check (`0x0B`, see the [BLE protocol](firmware/nrf5340_zephyr/docs/ble-protocol.md)) is experimental and not yet validated on hardware.

## Validation and licences

See the [validation checklist](docs/validation.md) and [engineering audit](docs/hardware-audit.md) for the checks still required before fabrication and use.

Original hardware uses CERN-OHL-S-2.0, original software uses Apache-2.0 and bench data uses CC-BY-4.0. See [licence scope](LICENSE.md) for third-party terms.

## Checks

```sh
python3 tools/check_repository.py
python3 tools/verify_firmware_offline.py
python3 tools/check_hardware.py  # requires KiCad 10
cd web
npm ci
npm test
npm run build
```
