# Myohm hardware

[`mainboard`](mainboard) is PCB v2, 39 × 33 mm, with an nRF5340, an AD5941 and an nPM1304. It is the fabricated board and the current firmware runs on it.

For nRF52832/BQ24074 boards, use the documentation for that hardware revision.

Open `mainboard/AllInOne.kicad_pro` in KiCad 10.0.3 with the standard KiCad libraries installed. The repository includes editable PCB and electrode sources.

`mainboard` matches the Gerbers exported on 10 April 2026, before the May 2026 order: same outline, components, drills, vias and tracks. Only the artwork changes (Myohm logo and no reference designators), plus rounding in the copper fill. The BOM lists the parts mounted in that order.

`mainboard` firmware target: `biomess_nrf5340/nrf5340/cpuapp`. [Pinout](../firmware/nrf5340_zephyr/docs/hardware-v2.md), [audit](../docs/hardware-audit.md).

There are two [3D-printable cases](case/README.md) for `mainboard`: [`placa-jst-ph`](case/placa-jst-ph/README.md) for the board with its battery connector, and [`placa-jst-ph-bateria-soldada`](case/placa-jst-ph-bateria-soldada/README.md) for the board with a 602535 battery soldered in place of the connector. Both have been checked in CAD only.

Use the BOM as a design reference. Check the [validation status](../docs/hardware-audit.md) before fabrication or use.

Original hardware contributions: **CERN-OHL-S-2.0**, with [scope and third-party exclusions](LICENSE.md).
