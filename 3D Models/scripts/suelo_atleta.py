"""Sombra de contacto para la planta de cada aparato y los apoyos de Titan."""

import numpy as np
from escena import BGFRAG
from iluminacion import posed
from scipy.ndimage import gaussian_filter, maximum_filter

SIZE = 128
FRAGMENT = BGFRAG.replace(
    "uniform float gym;", "uniform float gym; uniform sampler2D huella;"
).replace(
    "  col*=1.-min(shade,.85);",
    """  if(gym==5.) shade=texture(huella,p.xy/3.6+.5).r;
  col*=1.-min(shade,.85);""",
)


def footprint(mesh, track):
    v, f = mesh
    masks = []
    for pal in track[:37:9]:
        p, _ = posed(v, pal, False)
        # Muestrear también los interiores de caras largas de los bastidores.
        a = p[f.reshape(-1, 3)]
        a = a[(a[:, :, 2].min(1) < 0.25) & (np.ptp(a, axis=1).max(1) > 0.075)]
        u, w = np.triu_indices(12)
        q = (
            a[:, 0, None]
            + (a[:, 1, None] - a[:, 0, None]) * (u[:, None] / 11)
            + (a[:, 2, None] - a[:, 0, None]) * ((11 - w)[:, None] / 11)
        )
        p = np.vstack([p, q.reshape(-1, 3)])
        x, y = np.clip(((p[:, :2] / 3.6 + 0.5) * SIZE).astype(int), 0, SIZE - 1).T
        height = np.full((SIZE, SIZE), 3.0, "f")
        np.minimum.at(height, (y, x), p[:, 2].clip(0, 3))
        masks.append(
            sum(
                weight
                * gaussian_filter(maximum_filter(np.exp(-height / depth), 3), radius)
                for depth, radius, weight in [
                    (0.065, 1.35, 0.59),
                    (0.45, 3.8, 0.46),
                    (1.6, 7.8, 0.31),
                ]
            )
        )
    return (np.average(masks, axis=0).clip(0, 0.84) * 255).astype("B")
