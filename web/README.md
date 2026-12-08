# Laboratorio web Myohm

Abre el [laboratorio](https://lab.santiagofs.com/myohm/) y ejecuta un barrido en modo simulado para explorar las gráficas y exportar datos. Para medir con una placa, empieza con una resistencia conocida y pulsa **Conectar PCB**.

La conexión requiere Bluetooth y un navegador compatible con Web Bluetooth, como Chrome o Edge, desde HTTPS o localhost. Si otra app ya está conectada a la placa, desconéctala primero. Mantén la pestaña visible durante el barrido. Consulta el [protocolo BLE](../firmware/nrf5340_zephyr/docs/ble-protocol.md#advertising) para los nombres de placa admitidos.

El historial se guarda en el navegador. Exporta una copia si necesitas conservarlo y borra los datos del sitio en equipos compartidos. Las exportaciones identifican las mediciones simuladas.

## Desarrollo y despliegue

Desde `web/`, con Node.js 22:

```sh
npm ci
npm run dev
npm test
npm run build
```

Publica el contenido de `dist/` en un host HTTPS y conserva `dist/THIRD_PARTY_NOTICES.txt`. Tras cargar la versión de producción por primera vez, el laboratorio puede abrirse sin conexión.

## Prueba con placa

Comprueba un barrido con una resistencia conocida y compara la gráfica, la configuración efectiva y los datos exportados. Interrumpe una medición y verifica que la app indica el fallo y permite reconectar sin presentar la captura parcial como completa.
