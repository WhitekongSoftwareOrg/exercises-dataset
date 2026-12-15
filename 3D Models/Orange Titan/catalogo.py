"""Regenera el índice complementario desde las exportaciones locales."""
import gzip
import hashlib
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
TESTS = ROOT / "Pruebas de ejercicios"
WEIGHTS = TESTS / "Pesos libres"
CATALOG = TESTS / "Catálogo de pesos libres"
VIEWER = ROOT / "visor-pesos-libres"
FINAL = ROOT / "Jalón al pecho - Sin marca"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def resource(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    return path.relative_to(REPO).as_posix()


def link(label, path):
    return f"[{label}]({quote(str(Path(path).relative_to(ROOT.relative_to(REPO))))})"


def pulldown(folder):
    return dict(name=folder.name, blender=resource(next(folder.glob("*.blend"))),
                mp4=resource(next(folder.glob("Jal*.mp4"))),
                subtitles=resource(next(folder.glob("*.srt"))))


def check_animation(key):
    assets = VIEWER / "dist/assets"
    path = assets / f"{key}.json"
    meta = read(path)
    resource(assets / f"ref-{key}.webp")
    if meta.get("rig") or meta.get("sequence"):
        resource(assets / f"suelo-{key}.webp")
    else:
        resource(assets / f"{key}.webp")
    files = []
    if meta.get("rig"):
        files.extend([meta.get("base", "titan-base.bin"), f"ej-{key}.bin"])
        if meta.get("corrective"):
            files.append(meta["corrective"])
    else:
        for name, size in meta["chunks"]:
            if (assets / name).stat().st_size != size:
                raise ValueError(f"Tamaño incorrecto en {name}")
            files.append(name)
    for name in files:
        with gzip.open(assets / name) as stream:
            while stream.read(1024 * 1024):
                pass
    return resource(path)


def collect():
    names = {x["id"]: x["name"] for x in read(REPO / "data/exercises.json")}
    variants = [pulldown(p) for p in sorted(ROOT.glob("Orange Titan - *"))]
    items = [dict(id="0150", name="Jalón al pecho sin marca",
                  viewer=resource(ROOT / "visor-jalon/dist/index.html"),
                  versions=[pulldown(FINAL), *variants])]
    trials = {"0285": "01-Curl-alterno", "0334": "02-Elevacion-lateral",
              "0043": "03-Sentadilla"}
    for entry in read(VIEWER / "src/catalog.json"):
        key = entry["id"]
        pose = CATALOG / "poses" / f"{key}.json"
        data = read(pose)
        gif = REPO / data["source"]
        if data["id"] != key or hashlib.sha256(gif.read_bytes()).hexdigest() != data["sha256"]:
            raise ValueError(f"Referencia incorrecta para {key}")
        versions = []
        if (WEIGHTS / "Modelos" / f"{key}.glb").exists():
            versions.append(dict(name="Pesos libres",
                                 glb=resource(WEIGHTS / "Modelos" / f"{key}.glb"),
                                 blender=resource(WEIGHTS / "Blender" / f"{key}.blend"),
                                 mp4=resource(WEIGHTS / "Vídeos" / f"{key}.mp4")))
        if key in trials:
            versions.append(dict(name="Prueba inicial", mp4=resource(TESTS / f"{trials[key]}.mp4"),
                                 blender=resource(TESTS / "Blender" / f"{key}.blend"),
                                 viewer_blender=resource(TESTS / "Blender/Visor" / f"{key}.blend"),
                                 copper_blender=resource(TESTS / "Piel cobriza/Blender" / f"{key}.blend")))
        items.append(dict(id=key, name=entry["name"], aliases=entry["aliases"], rows=entry["rows"],
                          viewer=resource(VIEWER / "dist/index.html") + "#" + key,
                          animation=check_animation(key),
                          poses=resource(pose), versions=versions))
    if len({x["id"] for x in items}) != len(items):
        raise ValueError("ID repetido")
    for item in items:
        item["dataset_name"] = names[item["id"]]
    return items


if __name__ == "__main__":
    items = collect()
    output = REPO / "data/orange-titan.json"
    output.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Recursos por ejercicio", "",
             "Cada ID corresponde a una ficha del [dataset](../../data/exercises.json). "
             "La columna MP4 enlaza el clip principal disponible. Las poses proceden de las referencias de Gym visual.",
             "", "ID | Movimiento | Poses | MP4 | Blender | GLB", "---|---|---|---|---|---"]
    for item in sorted(items, key=lambda x: x["id"]):
        main = next(iter(item["versions"]), {})
        row = [item["id"], item["name"], link("JSON", item["poses"]) if "poses" in item else "—"]
        for field in ("mp4", "blender", "glb"):
            row.append(link(field.upper(), main[field]) if field in main else "—")
        lines.append(" | ".join(row))
    lines += ["", "## Versiones del jalón", "", "Proyecto | Escena | Vídeo | Subtítulos", "---|---|---|---"]
    for v in items[0]["versions"]:
        lines.append(" | ".join([v["name"], link("Blender", v["blender"]),
                                 link("MP4", v["mp4"]), link("SRT", v["subtitles"])]))
    (ROOT / "CATALOGO.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
