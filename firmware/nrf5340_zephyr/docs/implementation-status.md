# Firmware capabilities

The nRF5340 firmware supports Bluetooth discovery, configurable impedance sweeps, battery status and local measurement buffering. See the [BLE protocol](ble-protocol.md) for what clients can read and control.

Use the [validation matrix](validation-matrix.md) for test coverage and the [board bring-up guide](bring-up.md) for checks that require a physical board.

Current image size and SHA256 are build artifacts. Inspect them from the repository root with `make -C firmware/nrf5340_zephyr flash-dry-run` or from the firmware directory with `python3 tools/flash_firmware.py --dry-run --summary-json /tmp/biomess_flash_dry_run.json`. Use `make firmware-release-info` to inspect a release package and `make firmware-release-matches-build` to compare it with the local build.
