"""Carcasas de Myohm con cierre a presión: tapa y base.

Uso: python make_case.py [variante] [carpeta_salida]
Variantes: placa-jst-sh, placa-jst-ph-bateria-soldada. Sin argumentos, genera las dos.

Cotas en mm y en coordenadas de la placa de KiCad (x a la derecha, y hacia abajo).
z = 0 es la cara inferior de la placa; z = 1,6 la superior.
"""
import sys
from dataclasses import dataclass
from pathlib import Path
import cadquery as cq

# Placa
PX0, PX1, PY0, PY1, PR, PT = 127.38, 166.43, 45.08, 78.53, 2.0, 1.6
# Carcasa
GAP = 0.35          # holgura placa-pared
WALL = 1.4
FLOOR_OUT, FLOOR_IN = -2.2, -1.0   # el conector llega a -4,09: sobresale 1,9
ROOF = 1.2          # grosor del techo
FIT = 0.25          # holgura base-tapa, por lado
SNAP = 0.6          # altura del resalte: agarra SNAP - FIT = 0,35
SLOT = 0.6          # ranuras de la lengüeta del botón
NUB = 0.27          # deja 0,3 mm entre la lengüeta y el pulsador en reposo
CX, CY = (PX0 + PX1) / 2, (PY0 + PY1) / 2


def box(x0, x1, y0, y1, z0, z1):
    """Caja en coordenadas de KiCad; el modelo usa Y = -y."""
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).translate(
        ((x0 + x1) / 2, -(y0 + y1) / 2, (z0 + z1) / 2))


def slab(off, z0, z1):
    """Contorno de la placa ampliado `off`, entre z0 y z1."""
    return (cq.Workplane("XY").box(PX1 - PX0 + 2 * off, PY1 - PY0 + 2 * off, z1 - z0)
            .edges("|Z").fillet(PR + off).translate((CX, -CY, (z0 + z1) / 2)))


IX0, IX1, IY0, IY1 = PX0 - GAP, PX1 + GAP, PY0 - GAP, PY1 + GAP
OY0 = IY0 - WALL
USB_X, USB_Z = 143.08, 3.23
CN = (155.0, 59.05)


@dataclass(frozen=True)
class Variant:
    btn_x: float
    led: tuple          # (lado de la pared, x)
    ceil: float         # techo interior; la batería de 6 mm llega a 9,2
    tabs: list          # topes sobre el borde de la placa: (x0, x1, y0, y1)
    snaps: list         # resaltes del clic: (lado, inicio, fin)
    stops: list         # topes de la batería: (x0, x1, y0, y1, z0)


VARIANTS = {
    # Diseño actual de hardware/mainboard
    "placa-jst-sh": Variant(
        btn_x=131.2, led=("F", 152.6), ceil=10.0,
        tabs=[(127.0, 128.3, 57.5, 60.5), (127.0, 128.3, 65.5, 68.5),
              (165.95, 166.8, 54.5, 57.0), (165.95, 166.8, 72.0, 75.0),
              (155.0, 158.0, 78.0, 78.9), (134.5, 135.9, 44.7, 45.6)],
        snaps=[("L", 57.0, 67.0), ("R", 66.0, 76.0), ("B", 133.0, 143.0),
               ("B", 151.0, 161.0), ("F", 155.5, 163.5)],
        stops=[(139.5, 147.0, 51.9, 52.8, 5.4), (127.0, 129.0, 57.0, 58.2, 4.0),
               (127.0, 129.0, 72.0, 73.2, 4.0)]),
    # Placa fabricada, sin el conector JST PH y con la batería soldada. Sin topes:
    # los cables pasan entre el USB-C y la batería y rodean el lado de la antena.
    "placa-jst-ph-bateria-soldada": Variant(
        btn_x=153.5, led=("B", 134.75), ceil=10.2,
        tabs=[(127.0, 128.3, 57.5, 60.5), (127.0, 128.3, 65.5, 68.5),
              (166.0, 166.8, 60.0, 63.0),
              (163.6, 166.0, 44.7, 45.7), (134.0, 135.9, 44.7, 45.6)],
        snaps=[("L", 57.0, 67.0), ("R", 66.0, 76.0), ("B", 133.0, 143.0),
               ("B", 151.0, 161.0), ("F", 156.7, 164.2)],
        stops=[]),
}


def ridge(side, a, b, depth, grow=0.0):
    """Resalte triangular sobre el tetón de la base (o su ranura en la tapa)."""
    zc, h, o = -0.45, 0.35 + grow, GAP - FIT
    prof = [(-0.3, zc - h), (0, zc - h), (depth, zc), (0, zc + h), (-0.3, zc + h)]
    L = b - a + 2 * grow
    w = cq.Workplane("XZ").polyline(prof).close().extrude(L / 2, both=True)
    m = (a + b) / 2
    ang, pos = {"R": (0, (PX1 + o, -m, 0)), "L": (180, (PX0 - o, -m, 0)),
                "F": (90, (m, -(PY0 - o), 0)), "B": (-90, (m, -(PY1 + o), 0))}[side]
    return w.rotate((0, 0, 0), (0, 0, 1), ang).translate(pos)


def logo(top, width=30.0, depth=0.4):
    """Logotipo (design/myohm/myohm-editable.svg) para grabar; se lee con el USB-C hacia abajo."""
    s, h = width / 1338, 19.0   # semiancho del trazo en unidades del SVG

    def at(w, x, y):
        return w.translate((CX - (x - 710) * s, -CY + (y - 260) * s, top - depth))

    def bar(x, y0, y1):
        return at(cq.Workplane("XY").rect(2 * h * s, (y1 - y0) * s).extrude(1), x, (y0 + y1) / 2)

    def ring(x, y, r, half=0):
        """Anillo; half = -1 deja la mitad superior del SVG y 1 la inferior."""
        w = cq.Workplane("XY").circle((r + h) * s).circle((r - h) * s).extrude(1)
        if half:
            w = w.intersect(cq.Workplane("XY").rect(4 * r * s, 2 * r * s).extrude(1)
                            .translate((0, half * r * s, 0)))
        return at(w, x, y)

    parts = [ring(710, 260, 100)]
    for d in (0, 1020):                                            # m, m
        parts += [bar(x + d, 229, 360) for x in (60, 200, 340)]
        parts += [ring(x + d, 230, 70, -1) for x in (130, 270)]
    parts += [bar(415, 160, 286), bar(565, 160, 470), ring(490, 285, 75, 1)]     # y
    parts += [bar(1005, 234, 360), bar(855, 50, 360), ring(930, 235, 75, -1)]    # h
    w = parts[0]
    for q in parts[1:]:
        w = w.union(q)
    return w


def make_lid(v):
    top, btn = v.ceil + ROOF, v.btn_x
    s = slab(GAP + WALL, FLOOR_IN, top).faces(">Z").edges().fillet(1.6)
    s = s.cut(slab(GAP, FLOOR_IN - 1, v.ceil))
    if not v.stops:   # esquinas más vivas, para que quepan las de la batería
        s = s.cut(box(IX0, IX1, IY0, IY1, 3.0, v.ceil).edges("|Z").fillet(1.5))
    for x0, x1, y0, y1 in v.tabs:
        s = s.union(box(x0, x1, y0, y1, PT + 0.1, PT + 1.3))
    for x0, x1, y0, y1, z0 in v.stops:
        s = s.union(box(x0, x1, y0, y1, z0, v.ceil + 0.2))
    s = s.intersect(slab(GAP + WALL, FLOOR_IN, top).faces(">Z").edges().fillet(1.6))
    # USB-C: rebaje para el cuerpo del cable y paso del conector, abierto por abajo
    s = s.cut(box(USB_X - 6.5, USB_X + 6.5, OY0 - 1, OY0 + 0.9, FLOOR_IN - 1, USB_Z + 3.5))
    s = s.cut(box(USB_X - 4.8, USB_X + 4.8, OY0 - 1, IY0 + 0.1, FLOOR_IN - 1, USB_Z + 1.95))
    # Botón: lengüeta flexible
    for x in (btn - 1.4 - SLOT, btn + 1.4):
        s = s.cut(box(x, x + SLOT, OY0 - 1, IY0 + 0.05, FLOOR_IN - 1, 8.8))
    a, b = btn - 1.45, btn + 1.45
    s = s.cut(box(a, b, OY0 - 1, IY0 + 0.05, FLOOR_IN - 1, 0.2))
    s = s.cut(box(a, b, IY0 - 0.4, IY0 + 0.05, FLOOR_IN - 1, PT + 0.1))
    s = s.cut(box(a, b, IY0 - 0.4, IY0 + 0.05, 3.6, 8.8))
    s = s.cut(box(a, b, IY0 - NUB, IY0 + 0.05, PT, 3.7))
    s = s.union(box(btn - 1.0, btn + 1.0, OY0 - 0.4, OY0 + 0.1, 1.7, 3.5))
    # LED: agujero para un trozo de filamento transparente de 1,75 mm
    s = s.cut(cq.Workplane("XZ").circle(0.93).extrude(4, both=True).translate(
        (v.led[1], -OY0 if v.led[0] == "F" else -(PY1 + GAP + WALL), 2.65)))
    for sd, p, q in v.snaps:
        s = s.cut(ridge(sd, p, q, SNAP + 0.12, 0.08))
    return s.cut(logo(top))


def make_base(v):
    btn = v.btn_x
    s = slab(GAP + WALL, FLOOR_OUT, FLOOR_IN).faces("<Z").edges().fillet(0.6)
    s = s.union(slab(GAP - FIT, FLOOR_IN - 0.1, 0.0).cut(slab(-1.2, FLOOR_IN - 1, 1)))
    # Relleno bajo el USB-C, enrasado con el rebaje de la tapa
    s = s.union(box(USB_X - 4.65, USB_X + 4.65, OY0 + 0.7, IY0 + 0.6, FLOOR_IN - 0.1, 1.35))
    s = s.cut(box(USB_X - 6.5, USB_X + 6.5, OY0 - 1, OY0 + 0.9, USB_Z - 3.5, 5))
    s = s.union(box(USB_X - 6.35, USB_X + 6.35, OY0, OY0 + 0.75, FLOOR_IN - 0.1, USB_Z - 3.5))
    s = s.cut(box(PX0, PX1, PY0 - 0.2, PY1, 0.0, 5))
    # Cierre bajo la lengüeta del botón
    s = s.union(box(btn - 1.7, btn + 1.7, OY0, IY0 - 0.5, FLOOR_IN - 0.1, 0.0))
    for sd, p, q in v.snaps:
        s = s.union(ridge(sd, p, q, SNAP))
    # Ventana del conector magnético (cara de 21 x 7)
    s = s.cut(box(CN[0] - 10.8, CN[0] + 10.8, CN[1] - 3.8, CN[1] + 3.8, FLOOR_OUT - 1, 1))
    # Muesca para abrir con la uña
    s = s.cut(box(142.5, 151.5, PY1 + GAP + WALL - 0.8, PY1 + 5, FLOOR_IN - 0.5, FLOOR_IN + 0.01))
    return s


PARTS = {"tapa": make_lid, "base": make_base}


def export(name, out):
    # Orientación de impresión: tapa boca abajo; base apoyada
    for n, f in PARTS.items():
        p = f(VARIANTS[name])
        v = p.val()
        cq.exporters.export(p, str(out / f"{n}.step"))
        q = p.translate((-CX, CY, 0))
        if n == "tapa":
            q = q.rotate((0, 0, 0), (1, 0, 0), 180)
        q = q.translate((0, 0, -q.val().BoundingBox().zmin))
        cq.exporters.export(q, str(out / f"{n}.stl"), tolerance=0.02, angularTolerance=0.15)
        bb = q.val().BoundingBox()
        print(name, n, "sólidos", len(p.solids().vals()), "válido", v.isValid(), "mm3", round(v.Volume()),
              f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")


if __name__ == "__main__":
    here = Path(__file__).parent
    for name in sys.argv[1:2] or VARIANTS:
        export(name, Path(sys.argv[2]) if len(sys.argv) > 2 else here / name)
