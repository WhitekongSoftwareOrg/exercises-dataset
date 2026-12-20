"""Exporta la versión articulada en reposo sin modificar el GLB de Meshy."""

import json
import struct

import numpy as np
from anatomia import articulate, fingers, revised
from atleta import I, Pose
from hip_thrust import AXES, ROOT, titan
from iluminacion import posed
from scipy.spatial.transform import Rotation as R


def export():
    folder = ROOT.parent / "referencias/atleta/Titan"
    with (folder / "Titan.glb").open("rb") as f:
        f.seek(12)
        src = json.loads(f.read(struct.unpack("<II", f.read(8))[0]))
        f.read(8)
        original = f.read()
    j, v, f, _ = revised(titan())
    rest = Pose(j, j[0], I)
    # Separar el pulgar de la palma en la pose de edición.
    for s in (1, -1):
        articulate(rest, s, 0.065)
    p, n = posed(v, rest.finish(), False)
    p, n = AXES.inv().apply(p), AXES.inv().apply(n)
    out = {
        key: src[key]
        for key in [
            "asset",
            "scenes",
            "scene",
            "nodes",
            "materials",
            "meshes",
            "skins",
            "textures",
            "images",
            "samplers",
        ]
    }
    out.update(accessors=[], bufferViews=[])
    blob = bytearray()

    def view(data):
        blob.extend(bytes(-len(blob) % 4))
        out["bufferViews"].append(
            dict(buffer=0, byteOffset=len(blob), byteLength=len(data))
        )
        blob.extend(data)
        return len(out["bufferViews"]) - 1

    def accessor(values, kind, component=5126):
        a = np.array(values, dtype={5126: "<f4", 5125: "<u4", 5123: "<u2"}[component])
        info = dict(
            type=kind,
            count=len(a),
            componentType=component,
            bufferView=view(a.tobytes()),
        )
        if kind == "VEC3":
            info.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        out["accessors"].append(info)
        return len(out["accessors"]) - 1

    for img in out["images"]:
        source = src["bufferViews"][img["bufferView"]]
        start = source.get("byteOffset", 0)
        img["bufferView"] = view(original[start : start + source["byteLength"]])
    nodes = out["nodes"]
    skin = out["skins"][0]
    source = src["accessors"][skin["inverseBindMatrices"]]
    start = src["bufferViews"][source["bufferView"]]["byteOffset"]
    inverse = (
        np.frombuffer(original, "<f4", 16 * 38, start)
        .reshape(-1, 4, 4)
        .transpose(0, 2, 1)
    )
    world = list(np.linalg.inv(inverse))
    joints = skin["joints"]
    for _ in range(18):
        joints.append(len(nodes))
        nodes.append({})
        world.append(np.eye(4))
    # Los canales 38–45 del visor pertenecen al equipo de gimnasio.
    mapping = np.r_[np.arange(38), np.full(8, -1), np.arange(38, 56)]
    names = ["Index", "Middle", "Ring", "Pinky", "Thumb"]
    for s, k, side in [(1, 11, "Left"), (-1, 21, "Right")]:
        nodes[joints[k]]["children"] = []
        for i, base, length, _, first in fingers(s):
            parent = k
            for m, amount in enumerate((0, 0.43, 0.73)):
                slot = first + m
                joint = mapping[slot]
                pos = j[k] + base - [0, 0, length * amount]
                world[joint] = np.eye(4)
                world[joint][:3, 3] = AXES.inv().apply(
                    rest.r[slot].apply(pos) + rest.t[slot]
                )
                # El eje Y local apunta a la siguiente falange.
                world[joint][:3, :3] = (
                    AXES.inv() * rest.r[slot] * R.from_euler("x", -90, degrees=True)
                ).as_matrix()
                local = np.linalg.inv(world[parent]) @ world[joint]
                nodes[joints[joint]] = dict(
                    name=f"mixamorig:{side}Hand{names[i]}{m + 1}",
                    translation=local[:3, 3].tolist(),
                    rotation=R.from_matrix(local[:3, :3]).as_quat().tolist(),
                )
                nodes[joints[parent]].setdefault("children", []).append(joints[joint])
                parent = joint
    skin["inverseBindMatrices"] = accessor(
        np.linalg.inv(world).transpose(0, 2, 1), "MAT4"
    )
    out["materials"].append(
        dict(
            name="MAT_Titan_Muñequeras",
            pbrMetallicRoughness=dict(
                baseColorFactor=[0.009, 0.01, 0.014, 1],
                metallicFactor=0,
                roughnessFactor=0.85,
            ),
        )
    )
    out["materials"].append(
        dict(
            name="MAT_Titan_Manos",
            pbrMetallicRoughness=dict(
                baseColorFactor=[0.638, 0.216, 0.095, 1],
                metallicFactor=0,
                roughnessFactor=0.52,
            ),
        )
    )
    primitives = []
    faces = f.reshape(-1, 3)
    mat = np.where(
        v[:, 8] == 12,
        1,
        np.where(
            (v[:, 6] == np.float32(0.954477)) & (v[:, 7] == np.float32(0.688092)), 2, 0
        ),
    )
    for index in range(3):
        ids, idx = np.unique(
            faces[mat[faces[:, 0]] == index].ravel(), return_inverse=True
        )
        slots = mapping[v[ids, 9:13].astype(int)]
        assert slots.min() >= 0
        attrs = dict(
            POSITION=accessor(p[ids], "VEC3"),
            NORMAL=accessor(n[ids], "VEC3"),
            JOINTS_0=accessor(slots, "VEC4", 5123),
            WEIGHTS_0=accessor(v[ids, 13:], "VEC4"),
        )
        if index == 0:
            attrs["TEXCOORD_0"] = accessor(v[ids, 6:8], "VEC2")
        primitives.append(
            dict(
                attributes=attrs, indices=accessor(idx, "SCALAR", 5125), material=index
            )
        )
    out["meshes"][0]["primitives"] = primitives
    blob.extend(bytes(-len(blob) % 4))
    out["buffers"] = [dict(byteLength=len(blob))]
    header = json.dumps(out, separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    with (folder / "Titan-articulada.glb").open("wb") as file:
        file.write(
            struct.pack(
                "<4s4I",
                b"glTF",
                2,
                28 + len(header) + len(blob),
                len(header),
                0x4E4F534A,
            )
        )
        file.write(header)
        file.write(struct.pack("<II", len(blob), 0x004E4942))
        file.write(blob)


if __name__ == "__main__":
    export()
