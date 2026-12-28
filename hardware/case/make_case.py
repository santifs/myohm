"""Carcasa de Myohm: tapa, base y horquilla. Uso: python make_case.py [carpeta_salida]

Cotas en mm y en coordenadas de la placa de KiCad (x a la derecha, y hacia abajo).
z = 0 es la cara inferior de la placa; z = 1,6 la superior.
"""
import sys
from pathlib import Path
import cadquery as cq

# Placa
PX0, PX1, PY0, PY1, PR, PT = 127.38, 166.43, 45.08, 78.53, 2.0, 1.6
# Carcasa
GAP = 0.25          # holgura placa-pared
WALL = 1.4
FLOOR_OUT, FLOOR_IN = -2.9, -1.9   # el conector llega a -4,09: sobresale 1,2
FORK = 0.8          # grosor de la horquilla (cuello del conector: -1,09 a -2,39)
CEIL_IN, TOP = 10.0, 11.0   # batería hasta 9,2 + 0,8 de hueco por hinchado
FIT = 0.15          # holgura base-tapa
SNAP = 0.35         # interferencia del clic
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
BTN_X = 131.2
LED_X = 152.6
CN = (155.0, 59.05)

# Topes sobre el borde de la placa: (x0, x1, y0, y1)
TABS = [(127.0, 128.3, 57.5, 60.5), (127.0, 128.3, 65.5, 68.5),
        (165.95, 166.8, 54.5, 57.0), (165.95, 166.8, 72.0, 75.0),
        (155.0, 158.0, 78.0, 78.9), (134.5, 135.9, 44.7, 45.6)]
# Resaltes del clic: (lado, inicio, fin)
SNAPS = [("L", 57.0, 67.0), ("R", 66.0, 76.0), ("B", 133.0, 143.0), ("B", 151.0, 161.0), ("F", 155.5, 163.5)]


def ridge(side, a, b, depth, grow=0.0):
    """Resalte triangular sobre el tetón de la base (o su ranura en la tapa)."""
    zc, h, o = -0.9, 0.55 + grow, GAP - FIT
    prof = [(-0.3, zc - h), (0, zc - h), (depth, zc), (0, zc + h), (-0.3, zc + h)]
    L = b - a + 2 * grow
    w = cq.Workplane("XZ").polyline(prof).close().extrude(L / 2, both=True)
    m = (a + b) / 2
    ang, pos = {"R": (0, (PX1 + o, -m, 0)), "L": (180, (PX0 - o, -m, 0)),
                "F": (90, (m, -(PY0 - o), 0)), "B": (-90, (m, -(PY1 + o), 0))}[side]
    return w.rotate((0, 0, 0), (0, 0, 1), ang).translate(pos)


def make_lid():
    s = slab(GAP + WALL, FLOOR_IN, TOP).faces(">Z").edges().fillet(1.6)
    s = s.cut(slab(GAP, FLOOR_IN - 1, CEIL_IN))
    for x0, x1, y0, y1 in TABS:
        s = s.union(box(x0, x1, y0, y1, PT + 0.1, PT + 1.3))
    # Topes de la batería: delante (tras el USB-C) y lado de la antena
    s = s.union(box(139.5, 147.0, 51.9, 52.8, 5.4, CEIL_IN + 0.2))
    for y in (57.0, 72.0):
        s = s.union(box(127.0, 129.0, y, y + 1.2, 4.0, CEIL_IN + 0.2))
    s = s.intersect(slab(GAP + WALL, FLOOR_IN, TOP).faces(">Z").edges().fillet(1.6))
    # USB-C: rebaje para el cuerpo del cable y paso del conector, abierto por abajo
    s = s.cut(box(USB_X - 6.5, USB_X + 6.5, OY0 - 1, OY0 + 0.9, FLOOR_IN - 1, USB_Z + 3.5))
    s = s.cut(box(USB_X - 4.8, USB_X + 4.8, OY0 - 1, IY0 + 0.1, FLOOR_IN - 1, USB_Z + 1.95))
    # Botón: lengüeta flexible
    for x in (BTN_X - 1.9, BTN_X + 1.4):
        s = s.cut(box(x, x + 0.5, OY0 - 1, IY0 + 0.05, FLOOR_IN - 1, 8.8))
    a, b = BTN_X - 1.45, BTN_X + 1.45
    s = s.cut(box(a, b, OY0 - 1, IY0 + 0.05, FLOOR_IN - 1, 0.2))
    s = s.cut(box(a, b, IY0 - 0.5, IY0 + 0.05, FLOOR_IN - 1, PT + 0.1))
    s = s.cut(box(a, b, IY0 - 0.5, IY0 + 0.05, 3.6, 8.8))
    s = s.cut(box(a, b, IY0 - 0.12, IY0 + 0.05, PT, 3.7))
    s = s.union(box(BTN_X - 1.0, BTN_X + 1.0, OY0 - 0.4, OY0 + 0.1, 1.7, 3.5))
    # LED: agujero para un trozo de filamento transparente de 1,75 mm
    s = s.cut(cq.Workplane("XZ").circle(0.93).extrude(4, both=True).translate((LED_X, -OY0, 2.65)))
    for sd, p, q in SNAPS:
        s = s.cut(ridge(sd, p, q, SNAP + 0.15, 0.12))
    return s


def make_base():
    s = slab(GAP + WALL, FLOOR_OUT, FLOOR_IN).faces("<Z").edges().fillet(0.6)
    s = s.union(slab(GAP - FIT, FLOOR_IN - 0.1, 0.0).cut(slab(-1.2, FLOOR_IN - 1, 1)))
    # Relleno bajo el USB-C, enrasado con el rebaje de la tapa
    s = s.union(box(USB_X - 4.65, USB_X + 4.65, OY0 + 0.7, IY0 + 0.6, FLOOR_IN - 0.1, 1.35))
    s = s.cut(box(USB_X - 6.5, USB_X + 6.5, OY0 - 1, OY0 + 0.9, USB_Z - 3.5, 5))
    s = s.union(box(USB_X - 6.35, USB_X + 6.35, OY0, OY0 + 0.75, FLOOR_IN - 0.1, USB_Z - 3.5))
    s = s.cut(box(PX0, PX1, PY0 - 0.2, PY1, 0.0, 5))
    # Cierre bajo la lengüeta del botón
    s = s.union(box(BTN_X - 1.7, BTN_X + 1.7, OY0, IY0 - 0.5, FLOOR_IN - 0.1, 0.0))
    for sd, p, q in SNAPS:
        s = s.union(ridge(sd, p, q, SNAP))
    # Ventana del conector magnético (cara de 21 x 7)
    s = s.cut(box(CN[0] - 10.8, CN[0] + 10.8, CN[1] - 3.8, CN[1] + 3.8, FLOOR_OUT - 1, 1))
    # Tope trasero de la horquilla
    s = s.union(box(141.4, 142.4, 57.0, 61.1, FLOOR_IN - 0.1, FLOOR_IN + 0.7))
    # Muesca para abrir con la uña
    s = s.cut(box(142.5, 151.5, PY1 + GAP + WALL - 0.8, PY1 + 5, FLOOR_IN - 0.5, FLOOR_IN + 0.01))
    return s


def make_fork():
    """Entra de lado en el cuello del conector (17,5 x 3,5; 1,3 de alto)."""
    s = box(142.6, 165.0, CN[1] - 5.0, CN[1] + 5.0, FLOOR_IN, FLOOR_IN + FORK)
    s = s.cut(box(146.05, 170, CN[1] - 1.9, CN[1] + 1.9, -5, 5))
    return s.edges("|Z").chamfer(0.4)


PARTS = {"tapa": make_lid, "base": make_base, "horquilla": make_fork}

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
    # Orientación de impresión: tapa boca abajo; base y horquilla apoyadas
    for n, f in PARTS.items():
        p = f()
        v = p.val()
        print(n, "sólidos", len(p.solids().vals()), "válido", v.isValid(), "volumen mm3", round(v.Volume()))
        cq.exporters.export(p, str(out / f"{n}.step"))
        q = p.translate((-CX, CY, 0))
        if n == "tapa":
            q = q.rotate((0, 0, 0), (1, 0, 0), 180)
        q = q.translate((0, 0, -q.val().BoundingBox().zmin))
        cq.exporters.export(q, str(out / f"{n}.stl"), tolerance=0.02, angularTolerance=0.15)
        bb = q.val().BoundingBox()
        print("   ", round(bb.xlen, 1), "x", round(bb.ylen, 1), "x", round(bb.zlen, 1))
