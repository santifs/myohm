# Carcasas de Myohm

Hay dos carcasas para la placa fabricada ([`../mainboard`](../mainboard)) y **no son intercambiables**. Elige según tu batería.

| | [`placa-jst-ph-bateria-soldada`](placa-jst-ph-bateria-soldada/README.md) | [`placa-jst-ph`](placa-jst-ph/README.md) |
|---|---|---|
| **Conector de batería de la placa** | Quitado | Puesto (JST PH) |
| **Batería** | 602535 (35 × 25 × 6 mm), soldada | Hasta 4 × 20 × 20 mm |
| **Cierre** | A presión | Dos tornillos M2×6 |
| **Tamaño exterior** | 42,6 × 37,0 × 13,6 mm | 42,8 × 37,2 × 10,0 mm |
| **Saliente del conector magnético** | 1,9 mm | 2,9 mm |
| **Archivos para imprimir** | `tapa.stl` y `base.stl` | `lid.stl` y `base.stl`, o `print_both.3mf` |
| **Modelo editable** | [`make_case.py`](make_case.py) y STEP | `myohm_enclosure.scad` (OpenSCAD) |

Las dos están comprobadas en CAD. Ninguna se ha probado impresa.

## Encargar la de cierre a presión en JLC3DP

Sube `tapa.stl` y `base.stl` de `placa-jst-ph-bateria-soldada`, como dos archivos, en [jlc3dp.com](https://jlc3dp.com/3d-printing-quote):

| Opción | Elige |
|---|---|
| Unidades | mm |
| Tecnología | MJF (Multi Jet Fusion) |
| Material | PA12-HP Nylon |
| Color | Black (teñido) o Natural Gray |
| Acabado | Sin pintura ni alisado: cambian las medidas |
| Cantidad | 1 de cada pieza, para probar antes de pedir más |

- Las medidas siguen la [guía de diseño de JLC3DP](https://jlc3dp.com/help/article/3d-printing-design-guideline), con una excepción: el logo tiene 0,4 mm de profundidad y la guía aconseja 0,8. Puede quedar poco marcado.
- La tolerancia de MJF es de ±0,3 mm, parecida a lo que agarra el clic (0,35 mm). Si queda flojo, basta una tira fina de cinta en el borde; si queda duro, lija los resaltes de la base.
- No uses materiales con fibra de carbono ni metal: afectan al Bluetooth.

## Regenerar la de cierre a presión

Requiere Python con `cadquery`:

```bash
python hardware/case/make_case.py
```
