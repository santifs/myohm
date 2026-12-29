# Myohm hardware

PCB v2 uses an nRF5340, an AD5941 and an nPM1304. For nRF52832/BQ24074 boards, use the documentation for that hardware revision.

Open `mainboard/AllInOne.kicad_pro` in KiCad 10.0.3 with the standard KiCad libraries installed. The repository includes editable PCB and electrode sources.

Firmware target: `biomess_nrf5340/nrf5340/cpuapp`. [Pinout](../firmware/nrf5340_zephyr/docs/hardware-v2.md), [audit](../docs/hardware-audit.md).

There are three [3D-printable cases](case/README.md) and they are not interchangeable: [`placa-jst-ph`](case/placa-jst-ph/README.md) for the boards already fabricated, [`placa-jst-ph-bateria-soldada`](case/placa-jst-ph-bateria-soldada/README.md) for those boards with a 602535 battery soldered in place of the connector, and [`placa-jst-sh`](case/placa-jst-sh/README.md) for the current design. All have been checked in CAD only.

Use the BOM as a design reference. Check the [validation status](../docs/hardware-audit.md) before fabrication or use.

Original hardware contributions: **CERN-OHL-S-2.0**, with [scope and third-party exclusions](LICENSE.md).
