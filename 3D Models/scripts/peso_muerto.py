"""Prepara la luz de la guía 0032 con el cuerpo masculino de alta resolución."""

import numpy as np
from bastidores import CHROME, FRAME, GOLD, PLATE, RUBBER, Builder
from generar_lote import bundle, geometry_bytes
from iluminacion import VISOR, bake, read_asset
from suelo_atleta import footprint
from tecnica_peso_muerto import Y_BAR, generate, hand_patch
from titan import titan_geometry


def prepare():
    patch = hand_patch()
    bundle(VISOR / "palmas-0032.js", patch.tobytes())
    track = generate()
    bundle(VISOR / "guia-0032.js", track.tobytes())
    b = Builder(58)

    # Dividir el eje permite muestrear la luz entre los discos y las manos.
    def shaft(x, half, radius, material):
        b.cylinder([x - half, 0, 0], [x + half, 0, 0], radius, material, sides=64)

    for i in range(-12, 12):
        shaft((i + 0.5) * 0.056, 0.028, 0.014, CHROME)
    for sign in (-1, 1):
        for x, half, radius, mat in [
            (0.425, 0.003, 0.0146, FRAME),
            (0.655, 0.019, 0.036, CHROME),
            (0.842, 0.173, 0.024, CHROME),
            (0.79, 0.033, 0.234, PLATE),
            (0.79, 0.035, 0.211, RUBBER),
            (0.79, 0.036, 0.191, GOLD),
            (0.79, 0.037, 0.184, PLATE),
            (0.79, 0.038, 0.115, FRAME),
            (0.79, 0.039, 0.096, RUBBER),
            (0.79, 0.041, 0.063, CHROME),
            (0.79, 0.044, 0.042, FRAME),
            (0.85, 0.011, 0.04, GOLD),
            (1.016, 0.002, 0.021, FRAME),
        ]:
            shaft(sign * x, half, radius, mat)
    # Canales 59 a 63 reservados a las anotaciones, en el espacio de la escena.
    for sign in (-1, 1):
        x = sign * 0.29

        def line(a, c, slot, r=0.006):
            b.cylinder(a, c, r, GOLD, slot, sides=12)

        for y in [Y_BAR + 0.014, Y_BAR + 0.034]:
            line([x, y, 0.17], [x, y, 0.29], 1, 0.0038)
        line([x, Y_BAR + 0.014, 0.21], [x, Y_BAR + 0.034, 0.21], 1, 0.003)
        line([sign * 0.11, Y_BAR, 0.104], [sign * 0.305, Y_BAR, 0.104], 2, 0.006)
        for u in (0.25, 0.405):
            line(
                [sign * u, Y_BAR - 0.03, 0.195],
                [sign * u, Y_BAR - 0.03, 0.29],
                3,
                0.007,
            )
        slot = 4 if sign > 0 else 5
        end = [sign * 0.271, -0.323, 0.506]
        line([sign * 0.146, -0.323, 0.506], end, slot, 0.009)
        for dz in (-0.03, 0.03):
            line([sign * 0.235, -0.323, 0.506 + dz], end, slot, 0.009)
    bar, faces = b.finish()
    bundle(VISOR / "barra-guia-0032.js", geometry_bytes(bar, faces))
    bake("0032", track[:72], (bar, faces), VISOR, body_patch=patch, symmetric=True)
    body, indices, _, grips = titan_geometry(VISOR)
    # La barra descansa en el suelo solo al inicio. Proyectar los pies por separado.
    floor = footprint(
        (
            np.frombuffer(body, "<f4").reshape(-1, 17),
            np.frombuffer(indices, "<u4")[:grips],
        ),
        track,
    )
    path = VISOR / "sombras-0032.js"
    bundle(path, read_asset(path) + floor.tobytes())


if __name__ == "__main__":
    prepare()
