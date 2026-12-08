# Arquitectura del firmware

El nRF5340 ejecuta Zephyr y coordina las mediciones. El núcleo de aplicación configura el AD5941 por SPI, recibe los resultados del barrido y los transmite por Bluetooth. El núcleo de red ejecuta el controlador Bluetooth conectado por HCI IPC. El nPM1304 gestiona la alimentación y el botón de encendido.

- `boards/` define los pines y periféricos de la placa.
- `src/ad5940/` configura la adquisición y adapta la interfaz del AD5941 a Zephyr.
- `src/board_power.c` gestiona el PMIC. `src/ble_service.c` conecta los clientes con la adquisición y el estado de la placa.

Consulta el [pinout](hardware-v2.md), el [protocolo Bluetooth](ble-protocol.md) y la [guía de puesta en marcha](bring-up.md).
