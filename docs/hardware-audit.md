# Estado de validación del hardware

Myohm es un prototipo de ingeniería. Quedan pendientes la validación física y la aprobación del diseño para fabricación o uso sobre personas.

- **Placa.** La revisión estática registró 10 errores y 21 avisos ERC. No hay conexiones pendientes y la placa coincide con el esquema. El DRC da 2 errores y 12 avisos, propios del diseño que se fabricó: 2 pads del botón a 0,26 mm del borde (la regla pide 0,3) y 12 pistas que no acaban en el centro de su vía. Consulta el [informe ERC](../reports/erc-triage.md) y la [revisión eléctrica](electrical-review.md).
- **Alimentación y carga.** La entrada NTC utiliza una resistencia fija y no mide la temperatura de la celda. La batería de prueba carece de especificación verificada. El firmware habilita la carga a 100 mA y 4,15 V. Usa un pack compatible con protecciones de sobretensión, subtensión y sobrecorriente de descarga, y fusible térmico en ausencia de NTC. El botón (SW1) lleva una resistencia externa (R4) a una alimentación que se apaga en modo de reposo, además de la interna del nPM1304. Quedan por verificar el apagado y encendido con el botón, el consumo en reposo, el arranque de los reguladores y la respuesta térmica y ante fallos.
- **Interfaz de medida.** Verifica la amplitud y corriente de excitación, calibración, saturación y fugas en condiciones normales y de fallo. La placa no lleva protección ESD externa en los electrodos. Para cualquier protocolo con personas, la alimentación debe ser por batería y deben retirarse USB, SWD e instrumentos de banco. Consulta la [guía de seguridad](../README.md#safety).
- **Fabricación y radio.** Revisa huellas y lista de materiales frente a las fichas del fabricante, confirma las reglas de fabricación y valida la antena con la batería y la carcasa definitivas. Comprueba la polaridad del cable de la batería antes de enchufarlo o soldarlo.

La [lista de validación](validation.md) detalla las comprobaciones físicas pendientes.
