"""Publica las rutas del catálogo 3D en los datos y en el navegador sin conexión."""

import json
from pathlib import Path


def guardar(path, contenido):
    if path.read_text("utf8") != contenido:
        temporal = path.with_suffix(".tmp")
        temporal.write_text(contenido, encoding="utf8")
        temporal.replace(path)


def main():
    modelos = Path(__file__).resolve().parents[1]
    raiz = modelos.parent
    datos = raiz / "data/exercises.json"
    pagina = raiz / "index.html"
    ejercicios = json.loads(datos.read_text("utf8"))
    por_id = {fila["id"]: fila for fila in ejercicios}
    catalogo = (modelos / "visor/catalogo.js").read_text("utf8")
    for modelo in json.loads(catalogo.split("=", 1)[1].rstrip(";")):
        fila = por_id[modelo["id"]]
        original = fila.get("original_gif_url", fila["gif_url"])
        if (modelos / modelo["source"]).resolve() != (raiz / original).resolve():
            raise ValueError(f"Referencia original distinta para {fila['id']}")
        for ruta in (modelo["source"], modelo["video"], modelo["gif"],
                     "visor/" + fila["id"] + ".js", "index.html"):
            if not (modelos / ruta).is_file():
                raise FileNotFoundError(modelos / ruta)
        fila.update(original_gif_url=original,
                    gif_url=modelos.name + "/" + modelo["gif"],
                    mp4_url=modelos.name + "/" + modelo["video"],
                    model_url=modelos.name + "/index.html#" + fila["id"])

    html = pagina.read_text("utf8")
    inicio = html.index("  const EXERCISES = ") + len("  const EXERCISES = ")
    fin = html.index(";\n", inicio)
    embebido = json.dumps(ejercicios, ensure_ascii=False, separators=(",", ":"))
    guardar(pagina, html[:inicio] + embebido.replace("</", "<\\/") + html[fin:])
    guardar(datos, json.dumps(ejercicios, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
