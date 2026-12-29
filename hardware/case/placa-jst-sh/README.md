# Carcasa de Myohm: placa nueva (JST SH)

> **Solo para el diseño actual de la placa**, todavía sin fabricar. No sirve para las placas ya fabricadas, con conector JST PH. [¿Qué placa tengo?](../README.md)

**Diseño comprobado en CAD; no se ha impreso ni probado.** Corresponde a la placa con conector JST SH, botón a la izquierda y sin agujeros de fijación.

![Carcasa cerrada, cara de los electrodos, logo y perfil](carcasa.png)

Medidas exteriores: 42,6 × 37,0 × 13,4 mm, sin contar el conector. La cara del conector magnético sobresale 1,9 mm de la base. No lleva tornillos. El logo va grabado 0,4 mm en la tapa, con trazos de 0,85 mm.

| Pieza | Función |
|---|---|
| `tapa` | Aloja la batería, sujeta los bordes de la placa y lleva la lengüeta del botón |
| `base` | Cierra a presión y apoya la placa por debajo |

## Impresión

- PA12 (MJF) o PETG. Para encargarla, sigue la [guía de JLC3DP](../README.md#encargar-las-de-cierre-a-presión-en-jlc3dp).
- El PLA puede partir la lengüeta del botón.
- Los STL ya están orientados: la tapa, boca abajo; la base, plana.
- Empieza por la base para comprobar el ajuste con la placa.

## Montaje

![Despiece y corte](montaje.png)

1. Programa y prueba la placa antes de cerrar: los contactos de programación quedan dentro.
2. Pega una lámina aislante de 0,3 mm sobre los chips.
3. Comprueba la polaridad de la batería con un polímetro y enchúfala.
4. Coloca la batería hacia el lado contrario a la antena. Fíjala con espuma fina, sin comprimirla: deja libres los 0,8 mm previstos por si se hincha.
5. Mete la placa y la batería en la tapa, y cierra la base hasta el clic sin pellizcar los cables.
6. Opcional: pega un trozo de filamento transparente de 1,75 mm en el agujero del LED, sin tocarlo.

Para abrirla, usa la muesca del borde trasero.

## Límites

- El modelo supone una batería de 35 × 25 × 6 mm. Mide la tuya con su circuito de protección: una de 37 mm entra, pero tapa parte de la antena.
- Sin probar: el clic, el tacto del botón, la rigidez de la base (1,2 mm), el Bluetooth y el calentamiento durante la carga.
- No es estanca.

## Regenerar

Requiere Python con `cadquery`:

```bash
python hardware/case/make_case.py placa-jst-sh
```
