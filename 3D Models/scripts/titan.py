"""Malla de pesos libres adaptada a las pistas del visor y a sus dos tipos de agarre."""
import base64
import gzip

import numpy as np

TITAN_IDS = {"0585", "0576", "0739", "0662"}


def titan_geometry(folder):
    # The final two integers delimit the shared body and the closed grips.
    script = (folder / "titan.js").read_text("ascii")
    data = gzip.decompress(base64.b64decode(script.split('"')[3]))
    vertices, count = map(int, np.frombuffer(data, "<u4", 2))
    body, grips = map(int, np.frombuffer(data[-8:], "<u4"))
    return data[8:8+68*vertices], data[8+68*vertices:8+68*vertices+4*count], body, grips


def titan_mesh(mesh, code, folder):
    data, indices, body, grips = titan_geometry(folder)
    v = np.frombuffer(data, "<f4").reshape(-1, 17)
    f = np.frombuffer(indices, "<u4")
    faces = np.r_[f[:body], f[grips:]] if code == "0662" else f[:grips]
    return dict(mesh, p=v[:, :3], j=v[:, 9:13].astype(int), w=v[:, 13:], idx=faces)
