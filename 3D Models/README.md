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

## Importar un vídeo de perfil

El [ejercicio 9001](index.html#9001) usa una repetición del vídeo aportado. Se tomó el intervalo de 1 a 4,75 segundos y se recortó un área de 860 × 850 píxeles desde `(120, 530)` en la toma vertical. El archivo [Blender](blender/9001.blend) incluye la acción del personaje y el equipo animado.

Desde la raíz del repositorio, en Linux con Blender 5.2, FFmpeg y EGL, se puede repetir la captura con estos comandos. La versión de MediaPipe indicada es la que se probó para esta importación.

```bash
python3.12 -m venv .venv
.venv/bin/pip install 'mediapipe==0.10.32' scipy pillow moderngl glcontext

.venv/bin/python '3D Models/scripts/detectar_video.py' /ruta/al/video.mp4 \
  --id 9001 --nombre 'incline seated cable triceps extension' --equipo cable \
  --inicio 1 --fin 4.75 --recorte 120 530 860 850 --lado-visible derecho \
  --perfil inclinado --referencia videos/9001-referencia.gif \
  --salida '3D Models/poses/9001.json'

.venv/bin/python '3D Models/scripts/generar_lote.py' --ids 9001 --blender-datos /tmp/9001-pista.json

blender -b '3D Models/assets/3D Models.blend' --python-exit-code 1 \
  --python '3D Models/scripts/exportar_blender.py' -- \
  /tmp/9001-pista.json '3D Models/blender/9001.blend'

.venv/bin/python '3D Models/scripts/verificar_lote.py' --ids 9001
.venv/bin/python '3D Models/scripts/actualizar_coleccion.py'
```

Para otro ejercicio, asigna un ID libre, añade su nombre a `scripts/seleccion.tsv` y registra su ficha en el JSON con la ruta a la referencia y una miniatura de 180 × 180. El archivo de poses registra los 33 puntos y la confianza para cada muestra, el intervalo y el recorte. El perfil `inclinado` se diseñó para extensiones bilaterales de codo sobre banco inclinado vistas de lado. Mantiene el apoyo de piernas, suaviza la rotación del antebrazo visible y reconstruye el brazo ocluido por simetría. La flexión de muñeca se estima con los puntos del índice y del meñique, y los nudillos se alinean con la barra para mantener el agarre prono. Para otros movimientos se puede reutilizar la detección y definir un perfil de retargeting apropiado.

El [ejercicio 9002](index.html#9002) es un hip thrust vertical en máquina. Para regenerarlo, cambia el identificador y las rutas de salida a `9002` y sustituye los argumentos de captura por los siguientes:

```bash
--id 9002 --nombre 'vertical machine hip thrust' --equipo 'leverage machine' \
  --inicio 20.5 --fin 25.5 --pre-roll 2.5 --recorte 140 330 775 1160 \
  --lado-visible derecho --perfil hip-thrust-vertical
```

El perfil fija ambos pies en la plataforma y las manos en los agarres verticales, con los pulgares hacia arriba. El ascenso y el avance de la pelvis en la toma lateral marcan la fase de la repetición. La flexión de rodillas se reduce de forma gradual hasta el punto más alto y el rodillo acompaña a la pelvis.

El [ejercicio 9003](index.html#9003) reconstruye una apertura inversa con poleas cruzadas a partir del [Short de BETWEEN IRONS fitnes club](https://www.youtube.com/shorts/eVWaq9YHbTQ). Para regenerarlo desde una copia local del vídeo, usa el mismo flujo con las rutas de salida de `9003` y estos argumentos de captura:

```bash
--id 9003 --nombre 'standing crossed cable reverse fly' --equipo cable \
  --inicio 0.42 --fin 4.5 --recorte 15 350 580 485 --perfil apertura-inversa \
  --fuente-url 'https://www.youtube.com/shorts/eVWaq9YHbTQ' --credito 'BETWEEN IRONS fitnes club'
```

El perfil reconstruye por separado los segmentos hombro–codo y codo–muñeca de cada brazo. Usa los puntos 3D para el plano horizontal y la imagen para la elevación. Las poleas quedan por encima de la cabeza y cada cable se une al agarre de la mano contraria.
