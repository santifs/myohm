# Estado de validación del hardware

Myohm es un prototipo de ingeniería. Quedan pendientes la validación física y la aprobación del diseño para fabricación o uso sobre personas.

- **Placa.** La revisión estática registró 10 errores y 21 avisos ERC. El DRC y la comprobación de paridad con el esquema terminaron sin incidencias en la revisión documentada. Consulta el [informe ERC](../reports/erc-triage.md) y la [revisión eléctrica](electrical-review.md).
- **Alimentación y carga.** La entrada NTC utiliza una resistencia fija y no mide la temperatura de la celda. La batería de prueba carece de especificación verificada. El firmware habilita la carga a 100 mA y 4,15 V. Usa un pack compatible con protecciones de sobretensión, subtensión y sobrecorriente de descarga, y fusible térmico en ausencia de NTC. Quedan por verificar el arranque de los reguladores y la respuesta térmica y ante fallos.
- **Interfaz de medida.** Verifica la amplitud y corriente de excitación, calibración, saturación y fugas en condiciones normales y de fallo. La protección ESD (IC1) queda en el lado del AD5941, detrás de los condensadores de aislamiento, y no se monta por defecto. Tiene caminos a los raíles de alimentación: antes de montarla, mide su efecto sobre la impedancia. Para cualquier protocolo con personas, la alimentación debe ser por batería y deben retirarse USB, SWD e instrumentos de banco. Consulta la [guía de seguridad](../README.md#safety).
- **Fabricación y radio.** Revisa huellas y lista de materiales frente a las fichas del fabricante, confirma las reglas de fabricación y valida la antena con la batería y la carcasa definitivas. El conector de batería (CN2, JST SH) lleva el positivo en el pin 1: comprueba la polaridad del cable antes de enchufarlo. La placa no tiene agujeros de fijación; la carcasa debe sujetarla por los bordes.

La [lista de validación](validation.md) detalla las comprobaciones físicas pendientes.
