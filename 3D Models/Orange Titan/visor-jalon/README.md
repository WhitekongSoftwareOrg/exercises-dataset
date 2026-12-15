# Jalón al pecho en 3D

Abre **Jalón al pecho 3D.html** en un navegador con WebGL 2 y DecompressionStream. El archivo incluye la escena, la voz, la música, los subtítulos y el motor de visualización. No necesita conexión a internet. Pulsa reproducir para activar el sonido. La locución empieza en el segundo cinco, tras la introducción musical.

La cámara gira al arrastrar. La rueda acerca o aleja, el botón derecho desplaza el encuadre y R lo restablece. En una pantalla táctil usa uno o dos dedos. Espacio reproduce o pausa, las flechas saltan cinco segundos y C conmuta los subtítulos. El botón Gimnasio permite aislar la máquina y el personaje.

La vista de frente está ligeramente girada para despejar la barra. Al pasar directamente detrás de la torre de pesas, su estructura se vuelve translúcida. Para revisar la retracción, selecciona Espalda y reproduce el capítulo Retracción escapular.

## Edición

El sitio distribuible está en dist. Para probarlo localmente, ejecuta desde esta carpeta:

    python3 -m http.server 8764 --bind 127.0.0.1 --directory dist

Para modificar el visor instala sus dependencias con npm ci. Edita src/app.js, src/scene.js, dist/index.html o dist/style.css. Después ejecuta npm run build y python3 tools/offline.py para volver a generar el HTML portátil. Los recursos binarios ya están incluidos.

## Datos de Blender

La fuente es la escena «01 · Movimiento» de la versión sin marca. Se mantienen los metros y el eje Z vertical. Se exportan 1.112 muestras a 24 fps. La pista de sonido marca el tiempo y permite buscar una pose sin simular desde el inicio. La malla principal conserva 73.842 vértices y 147.434 triángulos. La versión para renderizado por software reutiliza sus normales y reduce los triángulos visibles a 33.910. Los materiales se adaptaron a Three.js. Se simplificó el gimnasio, se separaron las torres auxiliares para dejar sitio a la cámara y se omitió el puente entre ellas.

Para regenerar los datos en Linux con Blender 5.3, Python 3.13, NumPy, meshoptimizer 0.2.30a0 y FFmpeg, conserva la carpeta de Blender contigua y ejecuta estos comandos desde visor-jalon. Se usan ficheros temporales en /tmp. No ejecutes dos exportaciones a la vez.

    bash run.sh tools/motion.py
    bash run.sh tools/geometry.py
    python3 tools/pack.py
    python3 tools/optimize.py
    ffmpeg -y -i '../Jalón al pecho - Sin marca/Mezcla.wav' -c:a libmp3lame -b:a 192k dist/audio.mp3
    npm run build
    python3 tools/offline.py

La exportación verifica índices y valores finitos. La compresión de la animación con 24 componentes produjo una desviación máxima de 0,37 mm en las poses muestreadas antes de simplificar los índices para renderizado por software. Las máscaras de color proceden de los atributos «Aviso» y «Zona escapular» de Blender.
