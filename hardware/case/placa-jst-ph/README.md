# Myohm enclosure: fabricated board (JST PH)

> **Only for the board already fabricated**: large JST PH battery connector, button next to it and two mounting holes. It does not fit the current design in `hardware/mainboard`. [Which board do I have?](../README.md)
>
> **Battery:** 4 × 20 × 20 mm at most. A 602535 (35 × 25 × 6 mm) does not fit; for that battery soldered to the board, use [`placa-jst-ph-bateria-soldada`](../placa-jst-ph-bateria-soldada/README.md).

Two-part printable case for this board, closed with two screws. The source is [`myohm_enclosure.scad`](myohm_enclosure.scad) (OpenSCAD 2021+). Every dimension is a parameter at the top of the file.

![Top](img/top.png) ![USB and button](img/usb_button.png) ![Magnetic connector](img/bottom_connector.png) ![Exploded view](img/exploded.png)

- **Outside:** 42.8 × 37.2 × 10.0 mm.
- **Base:** 1.2 mm under the PCB. The magnetic connector CN1 stands 2.9 mm proud of the base, so the cable snaps onto it with no recess around it. To change this, adjust `base_floor`.
- **Lid:** 6 mm of clearance above the PCB. The tallest part there is the JST battery connector at 5.5 mm. The battery sits in a 22 × 20.4 mm pocket on the underside of the lid; fix it with double-sided tape. That pocket fits a 4 × 20 × 20 mm LiPo.
- **Button:** a flexing tab in the wall presses SW1. The tab is cut by two slots and is open at the parting line.
- **USB-C:** a 12.6 × 6.8 mm opening, large enough for the cable overmould to reach the receptacle.
- **LED:** a 3 × 1.8 mm window in the side wall next to D1, open at the parting line. The light is seen from the side. `led_mode="hole"` makes a hole in the lid instead, and `led_mode="skin"` leaves a 0.4 mm skin over the LED, which suits translucent filament.
- **Logo:** engraved 0.45 mm deep on the lid. It is drawn from the geometry of `design/myohm/myohm-editable.svg`.

## Print and assemble

Print `base.stl` with its outside face on the bed and `lid.stl` with the logo on the bed. Neither part needs supports. Use PETG or PLA with 0.2 mm layers. `print_both.3mf` contains both parts laid out for printing.

Assemble with 2 × M2×6 countersunk screws (DIN 965). They go in from the base, through the PCB, and self-tap into the lid bosses. If you use M2 heat-set inserts, set `pilot_d = 3.2`.

To export the STL files:

```
openscad -D 'part="base"' -o base.stl myohm_enclosure.scad
openscad -D 'part="lid"'  -o lid.stl  myohm_enclosure.scad
```

## Checks

- The geometry was checked against the 3D model of the board exported from KiCad 10 (`kicad-cli pcb export stl`): no point of the board is inside either part.
- **Not yet checked with a print:** the click and travel of the button, the fit around CN1, and that the cable connector mates fully at 2.9 mm.
