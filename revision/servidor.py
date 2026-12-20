"""Revisión local del catálogo. Ejecutar con python3 revision/servidor.py."""
import csv
import hashlib
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
APP = Path(os.environ.get("BETWEEN_IRONS", ROOT.parent / "Between-Irons")).resolve()
VIEW = APP / "public/visor"
LAB = ROOT / "3D Models"
STATE = Path(os.environ.get("REVISION_FILE", HERE / "validaciones.json"))
LOCK = threading.Lock()
PORT = int(os.environ.get("PORT", 8474))
# Filas del CSV (cabecera = 1) con equivalencias adicionales por revisar.
EXTRAS = {64:"0585", 222:"0585", 106:"0032", 133:"0576", 340:"0662", 356:"0739", 286:"9286"}
APPROVED = "bb198a585640c3c04091a6b208d56448b69458eee1572fb1775014854faed33e"

def fingerprint(files):
    h = hashlib.sha256()
    for path in sorted(files):
        h.update(path.read_bytes())
    return h.hexdigest()

def catalog():
    with (HERE / "ejercicios-catalogo.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = {i:dict(row=i, name=n, group=g.capitalize(), equipment=m)
                for i,(n,g,m) in enumerate(list(csv.reader(f, delimiter=";"))[1:], 2)}
    models = {}
    scenes = APP / "src/features/training/scenes.json"
    if scenes.exists():
        for scene in json.loads(scenes.read_text()):
            code = scene["id"]
            special = code == "0150"
            files = list((VIEW / "assets").glob(code+"*"))
            if special:
                files.append(VIEW / "jalon/app.js")
            else:
                manifest = VIEW / f"assets/{code}.json"
                if not manifest.exists():
                    continue
                chunks = json.loads(manifest.read_text()).get("chunks", [])
                if any(not (VIEW / "assets" / file).exists() for file,_ in chunks):
                    continue
            if not all(p.is_file() for p in files):
                continue
            key = "app-"+code
            models[key] = dict(name=scene["name"], version=fingerprint(files),
                               thumb=f"/app/mini/{code}.webp",
                               url="/app/jalon/index.html" if special else "/app/scene.html#"+code)
            for i in scene["rows"]:
                if i in rows and rows[i]["name"] in scene["aliases"]:
                    rows[i]["model"] = key
    for item in json.loads((LAB/"visor/catalogo.js").read_text().split("=",1)[1].strip().rstrip(";")):
        code = item["id"]
        motion = LAB / f"visor/{code}.js"
        if motion.exists():
            files = [motion, LAB / "visor/malla.js"]
            if code == "9286" or item.get("atleta"):
                files = [motion] + [LAB / "visor" / (name+".js") for name in
                    ("atleta",item["maquina"],"sombras-"+code,"shaders","agx","gimnasio")]
                if item.get("atleta"):
                    mesh = "titan-articulada.js" if item.get("articulada") else "titan-atleta.js"
                    files.extend((LAB / "visor" / mesh, LAB / "visor/suelo-atleta.js"))
                    for i in item["filas"]:
                        rows[i].setdefault("model","lab-"+code)
            if code == "0032":
                files = [motion, LAB / "visor.js", LAB / "peso-muerto.js", LAB / "peso-muerto.css"]
                files.extend(LAB / "visor" / (name+".js") for name in
                             ("titan", "palmas-0032", "guia-0032", "barra-guia-0032", "sombras-0032", "gimnasio", "shaders", "agx", "suelo-atleta", "materiales"))
                files.append(LAB / "mp4/guia-0032.mp4")
                files.extend(LAB.glob("peso-muerto.mp3"))
            if code in {"0585","0576","0739","0662"}:
                files = [motion, LAB / "visor/titan.js", LAB / "visor/shaders.js"]
                if code == "0662":
                    files.append(LAB / "visor/suelo-atleta.js")
                if item["maquina"] or code == "0662":
                    files.extend([LAB / "visor/gimnasio.js", LAB / "visor/agx.js",
                                  LAB / f"visor/sombras-{code}.js"])
                if item["maquina"]:
                    files.append(LAB / ("visor/"+item["maquina"]+".js"))
            version = fingerprint(files)
            # Solo cambió el alta de las flexiones en visor.js. Ambas compilaciones
            # muestran la misma guía 0032. Cualquier otro cambio conserva su propia huella.
            if code == "0032" and version == "6996d3d2098f41a26e3b13e553f079c205e8629b99b3f47d89b9bf05dbd33daa":
                version = "93635748ba82a632c83abdbf41d675ea9c962e11b89a8bed7a5bdda07615d092"
            models["lab-"+code] = dict(name=item["titulo"], version=version,
                                       atleta=bool(item.get("atleta") or code=="9286"),
                                       thumb="/lab/visor/guia-0032.jpg" if code=="0032" else f"/lab/visor/{code}.jpg",url="/lab/index.html#"+code)
    # La ficha 354 usa la guía local. Se conserva app-0043 como alternativa.
    guide_files = [LAB / path for path in (
        "sentadilla.html", "sentadilla.js", "visor-sentadilla.js", "sentadilla.mp3",
        "mp4/guia-0043.mp4", "peso-muerto.css", "galeria.css",
    )]
    guide_files.extend(LAB / "visor" / (name+".js") for name in (
        "guia-0043", "palmas-0043", "barra-guia-0043", "sombras-0043", "suelo-0043",
        "titan", "gimnasio", "shaders", "agx",
    ))
    if all(path.is_file() for path in guide_files):
        models["lab-0043"] = dict(name="Sentadilla con barra · Guía 3D",
            version=fingerprint(guide_files), atleta=False,
            thumb="/lab/visor/guia-0043.jpg", url="/lab/sentadilla.html")
        if rows.get(354, {}).get("name") == "Sentadilla con barra":
            rows[354]["model"] = "lab-0043"
    for i,code in EXTRAS.items():
        if "lab-"+code in models:
            rows[i].setdefault("model","lab-"+code)
    return rows, models

ROWS, MODELS = catalog()
changes = json.loads(STATE.read_text()) if STATE.exists() else {}

def current(i):
    row = ROWS[i]
    key = f"{i}:{row['name']}"
    old = changes.get(key,{})
    model = old.get("model",row.get("model",""))
    version = MODELS.get(model,{}).get("version")
    prior = old.get("approved", APPROVED if i==353 and model=="app-0289" else None)
    valid = bool(version and prior == version)
    return dict(row, model=model if version else "", note=old.get("note",""),
                status="valid" if valid else "pending" if version else "missing",
                revision=old.get("revision",0), changed=bool(prior and not valid))

class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def reply(self, body, status=200):
        data = json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def translate_path(self, path):
        name = unquote(urlsplit(path).path).lstrip("/") or "index.html"
        if name in ("index.html","style.css","app.js"):
            return str(HERE/name)
        prefix,_,file = name.partition("/")
        root = {"app":VIEW,"lab":LAB,"videos":ROOT/"videos"}.get(prefix)
        if root:
            target=(root/file).resolve()
            if target.is_relative_to(root) and target.is_file() and target.suffix in {
                    ".html",".css",".js",".jpg",".png",".webp",".gif",".mp4",".bin",".json",".mp3"}:
                return str(target)
        return str(HERE/"404")

    def do_GET(self):
        if self.path == "/api":
            with LOCK:
                return self.reply(dict(rows=[current(i) for i in ROWS], models=MODELS))
        super().do_GET()

    def do_POST(self):
        if self.path != "/api" or self.headers.get("Content-Type") != "application/json" or self.headers.get("Origin") not in {
                f"http://localhost:{PORT}",f"http://127.0.0.1:{PORT}"}:
            return self.send_error(403)
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0 < length < 20000:
                raise ValueError
            req=json.loads(self.rfile.read(length))
            i,model,note=req["row"],req["model"],req["note"]
            if i not in ROWS or model not in ("",*MODELS) or not isinstance(note,str) or len(note)>2000:
                raise ValueError
            with LOCK:
                row=current(i)
                if req["revision"]!=row["revision"] or req["version"]!=MODELS.get(model,{}).get("version"):
                    return self.reply({"error":"Recarga la página para ver los últimos cambios."},409)
                entry=dict(note=note,revision=row["revision"]+1,approved=req["version"] if req["valid"] else None)
                if model != ROWS[i].get("model",""):
                    entry["model"]=model
                key=f"{i}:{row['name']}"
                tmp=STATE.with_suffix(".json.tmp")
                tmp.write_text(json.dumps({**changes,key:entry},ensure_ascii=False,indent=2))
                tmp.replace(STATE)
                changes[key]=entry
                return self.reply(current(i))
        except (ValueError,TypeError,KeyError):
            self.send_error(400)

if __name__=="__main__":
    print(f"http://localhost:{PORT}",flush=True)
    ThreadingHTTPServer(("127.0.0.1",PORT),Handler).serve_forever()
