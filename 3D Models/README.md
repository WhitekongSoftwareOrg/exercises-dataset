# 3D Models

Abre [la galería](index.html) desde la copia descargada. Puedes girar cada modelo, reproducir su MP4 y abrir ambos GIF. Los archivos comparten el ID de cuatro cifras del ejercicio. Por ejemplo, el peso muerto con barra tiene un [modelo interactivo](index.html#0032), un [MP4](mp4/0032.mp4), un [GIF 3D](gifs/0032.gif) y un [GIF original](../videos/0032-ila4NZS.gif).

| Carpeta | Contenido |
| --- | --- |
| [../videos](../videos) | GIF originales de Gym visual que sirven de referencia para detectar las poses. |
| [assets](assets) | Modelo editable de Blender, malla de render, texturas, pesos, huesos en reposo, acciones de referencia y detectores de cuerpo y manos. |
| [scripts](scripts) | Extracción de poses, animación, render, verificación y actualización del dataset. |
| [poses](poses) | Articulaciones medidas en cada dibujo de referencia, duración de los fotogramas y SHA-256 del GIF de origen. |
| [visor](visor) | Malla compartida, movimientos por ID, máquinas, correcciones de superficie, miniaturas y catálogo para WebGL. |
| [mp4](mp4) | Vídeos H.264 a 24 fps, con la referencia original a la izquierda. |
| [gifs](gifs) | Animaciones en bucle de la vista 3D. |

## Regenerar desde un clon

En Windows se necesita Python 3.12 de 64 bits, un controlador con OpenGL 3.3 y los ejecutables `ffmpeg` y `ffprobe` en el PATH. La composición de los MP4 utiliza la fuente Segoe UI de Windows. Ejecuta en PowerShell desde la raíz del repositorio.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ".\3D Models\scripts\requirements.txt"
& ".\3D Models\scripts\generar.ps1" -Python ".\.venv\Scripts\python.exe" -Ids '0032'
```

Omite `-Ids` para regenerar la selección completa. El lanzador lee los GIF originales, reutiliza las poses cuya huella sigue vigente, genera los archivos del visor, MP4 y GIF y verifica el resultado. Al escribir en la carpeta de la colección, también actualiza `gif_url`, `original_gif_url`, `mp4_url` y `model_url` en el JSON y en el navegador de ejercicios.

Para repetir la detección y el render desde cero, usa una carpeta de salida vacía en la misma unidad. La galería de esa salida enlaza a los GIF originales del clon.

```powershell
& ".\3D Models\scripts\generar.ps1" -Python ".\.venv\Scripts\python.exe" -Ids '0032' -Salida ".\salida-0032"
```

## Editar el modelo o añadir un ejercicio

Abre [3D Models.blend](assets/3D%20Models.blend) con Blender 5.2. La capa **Personaje** contiene la superficie y el vestuario. **Anatomía interna** permite inspeccionar músculos, tendones, ligamentos y referencias óseas. El bloque de texto **LEER · Controles y procedencia** explica el rig. Las texturas están empaquetadas en el archivo.

El visor y el render por lotes usan [modelo.npz](assets/modelo.npz). Para reconstruirlo desde las superficies, coordenadas UV, pesos y huesos de [assets/mesh](assets/mesh), ejecuta `.\.venv\Scripts\python.exe ".\3D Models\scripts\preparar_modelo.py"`. Los cambios que hagas en Blender deben reflejarse en esas entradas para llegar al render. Las tres acciones de referencia llevan sus transformaciones por hueso en [assets/acciones](assets/acciones).

Para incorporar otro ejercicio, localiza su ID en [exercises.json](../data/exercises.json) y añade el ID y el título a [seleccion.tsv](scripts/seleccion.tsv), separados por un tabulador. Revisa su familia de movimiento, agarres y apoyos en [perfiles.py](scripts/perfiles.py) y [movimiento.py](scripts/movimiento.py). Las máquinas también usan [maquinas.py](scripts/maquinas.py) y [bastidores.py](scripts/bastidores.py). Genera primero en una salida aparte y compara el ciclo con el GIF original. Los fotogramas entre las posturas observadas se estiman con el rig.

[Comprobación.csv](Comprobaci%C3%B3n.csv) reúne las medidas del vídeo, el movimiento y la referencia. [Revisión de deformaciones.csv](Revisi%C3%B3n%20de%20deformaciones.csv) señala intervalos de compresión o estiramiento para inspección visual. Consulta también la [procedencia de los recursos](../NOTICE.md).
