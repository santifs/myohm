# Myohm nRF5340 firmware

Research/teaching candidate for the nRF5340 + AD5941 + nPM1304 mainboard. The AD5940 family API name is retained in code; the populated schematic part is AD5941BCPZ.

Start with [the repository firmware instructions](../README.md), [BLE protocol](docs/ble-protocol.md), [hardware pinout](docs/hardware-v2.md) and [engineering audit](../../docs/hardware-audit.md).

## Build

Use nRF Connect SDK 3.3.0 / Zephyr 4.3.99 with its matching toolchain. From repository root, in an initialized NCS shell:

```sh
west build --sysbuild -b biomess_nrf5340/nrf5340/cpuapp firmware/nrf5340_zephyr -d firmware/nrf5340_zephyr/build -- -DBOARD_ROOT="$PWD/firmware/nrf5340_zephyr"
python3 tools/verify_firmware_offline.py
```

The USB-C connector is power-only. Programming requires a compatible SWD/J-Link connection; USB alone does not provide flashing or UART. No flashing is part of offline verification.

## Hardware notes

Check the [hardware validation status](../../docs/hardware-audit.md) before fabrication or use. The Nordic nPM1304 enables USB-C charging at 100 mA with a termination voltage of 4.15 V. Use a pack rated for these settings, with overvoltage, undervoltage and discharge overcurrent protection and a thermal fuse for this board without a cell NTC. See the [BLE reference](docs/ble-protocol.md) for sweep settings, experimental contact checks and device discovery.
