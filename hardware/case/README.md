# Carcasas de Myohm

Hay dos carcasas y **no son intercambiables**: cada una es para una versión de la placa principal. Míralo en tu placa antes de imprimir.

![Cómo distinguir las dos placas](que-placa-tengo.png)

| | [`placa-jst-ph`](placa-jst-ph/README.md) | [`placa-jst-sh`](placa-jst-sh/README.md) |
|---|---|---|
| **Placa** | La ya fabricada | La nueva, todavía sin fabricar |
| **Conector de batería** | JST PH, grande | JST SH, pequeño |
| **Botón** | Entre el USB-C y el conector de batería | En la esquina, a la izquierda del USB-C |
| **Agujeros en la placa** | Dos | Ninguno |
| **Cierre** | Dos tornillos M2×6 | A presión, sin tornillos |
| **Batería** | Hasta 4 × 20 × 20 mm | 35 × 25 × 6 mm (602535) |
| **Tamaño exterior** | 42,8 × 37,2 × 10,0 mm | 42,4 × 36,8 × 13,0 mm |
| **Saliente del conector magnético** | 2,9 mm | 2,1 mm |
| **Archivos para imprimir** | `base.stl` y `lid.stl`, o `print_both.3mf` | `base.stl` y `tapa.stl` |
| **Modelo editable** | `myohm_enclosure.scad` (OpenSCAD) | `make_case.py` (CadQuery) y STEP |

**La batería 602535 no cabe en `placa-jst-ph`**, tampoco soldada y sin el conector: necesita unos 7,3 mm sobre la placa y hay 6, y además choca con una de las torres de los tornillos.

Las dos están comprobadas en CAD. Ninguna se ha probado impresa.

## Archivos de cada placa

- `placa-jst-sh` corresponde al diseño actual de [`../mainboard`](../mainboard).
- `placa-jst-ph` encaja con la forma, los conectores y los agujeros que tenía `hardware/mainboard` hasta el commit `ac64957`. El cambio llegó en `f2cc2be`. Los archivos de fabricación actuales no son los de esta placa.
