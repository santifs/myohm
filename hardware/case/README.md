# Carcasas de Myohm

Hay tres carcasas y **no son intercambiables**. Elige según tu placa y tu batería.

![Cómo distinguir las dos placas](que-placa-tengo.png)

| | [`placa-jst-ph-bateria-soldada`](placa-jst-ph-bateria-soldada/README.md) | [`placa-jst-ph`](placa-jst-ph/README.md) | [`placa-jst-sh`](placa-jst-sh/README.md) |
|---|---|---|---|
| **Placa** | La ya fabricada, **sin** el conector de batería | La ya fabricada, con el conector JST PH | La nueva, todavía sin fabricar |
| **Batería** | 602535 (35 × 25 × 6 mm), soldada | Hasta 4 × 20 × 20 mm | 602535 con enchufe JST SH |
| **Cierre** | A presión | Dos tornillos M2×6 | A presión |
| **Tamaño exterior** | 42,6 × 37,0 × 13,6 mm | 42,8 × 37,2 × 10,0 mm | 42,6 × 37,0 × 13,4 mm |
| **Saliente del conector magnético** | 1,9 mm | 2,9 mm | 1,9 mm |
| **Archivos para imprimir** | `tapa.stl` y `base.stl` | `lid.stl` y `base.stl`, o `print_both.3mf` | `tapa.stl` y `base.stl` |
| **Modelo editable** | [`make_case.py`](make_case.py) y STEP | `myohm_enclosure.scad` (OpenSCAD) | [`make_case.py`](make_case.py) y STEP |

Todas están comprobadas en CAD. Ninguna se ha probado impresa.

## Encargar las de cierre a presión en JLC3DP

Sube `tapa.stl` y `base.stl` de **la misma carpeta**, como dos archivos, en [jlc3dp.com](https://jlc3dp.com/3d-printing-quote):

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

## Archivos de cada placa

- `placa-jst-sh` corresponde al diseño actual de [`../mainboard`](../mainboard).
- Las dos `placa-jst-ph` encajan con la forma, los conectores y los agujeros que tenía `hardware/mainboard` hasta el commit `ac64957`. El cambio llegó en `f2cc2be`. Los archivos de fabricación actuales no son los de esta placa.

## Regenerar las de cierre a presión

Requiere Python con `cadquery`:

```bash
python hardware/case/make_case.py
```
