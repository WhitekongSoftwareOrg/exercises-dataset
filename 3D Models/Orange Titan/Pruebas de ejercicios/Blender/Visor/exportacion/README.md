# Actualizar las poses del visor

Estos scripts procesan las tres escenas de esta carpeta con su distribución actual de materiales, luces y fotogramas. Conserva el nombre numérico de cada escena. Si cambias la piel, sincroniza el color de visualización del material Piel con su tono base.

Desde esta carpeta y con Blender, Python, NumPy, SciPy y embreex instalados, ejecuta en Bash los siguientes comandos. Se usa una carpeta temporal nueva para evitar reutilizar sombras de otra versión. El empaquetado actualiza los datos locales de la web. Las miniaturas, la panorámica y la tabla AgX se conservan.

```bash
set -e
src="$PWD"
export P="$(realpath ../../../../visor-titan)"
cd "$(mktemp -d)"
for id in 0285 0334 0043; do
  blender -b "$src/../$id.blend" --python-exit-code 1 -P "$src/export.py"
  python "$src/bake.py" "$id"
  python "$src/pack.py" "$id"
done
python "$P/tools/offline.py" "$P/../Pruebas de ejercicios/Visor 3D.html"
```

Para añadir otras animaciones, adapta los fotogramas de export.py, la lista de ejercicios en dist/index.html y la temporización en src/app.js. Después vuelve a compilar el JavaScript. Publicar los cambios en la web privada es un paso independiente.
