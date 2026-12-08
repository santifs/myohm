# Validación

Realiza las primeras mediciones con cargas patrón R/C en banco. USB puede usarse en banco con cargas pasivas y sin conexión a personas. La revisión de fuentes, el DRC y las pruebas simuladas cubren comprobaciones distintas de los ensayos físicos.

- **Fabricación.** Resuelve o justifica las incidencias ERC/DRC. Verifica huellas, lista de materiales, apilado y reglas con el fabricante. Genera y revisa los archivos de fabricación a partir de la misma revisión de placa.
- **Banco.** Comprueba continuidad, tensiones y arranque con corriente limitada. Mide precisión, fase, repetibilidad y saturación con patrones R/C. Verifica ruido, carga, protecciones, fugas, respuesta ante fallos y funcionamiento de radio.
- **Uso sobre personas.** Requiere revisión de riesgos, ensayos de la interfaz corporal y un protocolo aprobado. Usa batería y retira USB, SWD e instrumentos de banco. La protección automática al conectar USB durante una medida sigue pendiente de validación.

Registra la revisión de placa y firmware, el equipo, las condiciones y los resultados. Consulta los [hallazgos de hardware](hardware-audit.md) y la [verificación de firmware](../firmware/nrf5340_zephyr/docs/verification.md).
