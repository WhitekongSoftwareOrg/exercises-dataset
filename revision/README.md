# Revisión del catálogo del gimnasio

Desde la raíz, ejecuta `python3 revision/servidor.py` y abre http://localhost:8474/.
Solo usa la biblioteca estándar de Python. El servidor escucha en la interfaz local.
Busca Between-Irons junto al repositorio. Usa la variable de entorno
`BETWEEN_IRONS` para indicar otra ruta. Reinicia el servidor al actualizar los modelos.

El CSV es una copia de la lista del gimnasio y mantiene el orden y las filas repetidas.
Los números de fila incluyen la cabecera. La asociación inicial usa las filas y los alias
de `src/features/training/scenes.json`. También hay seis propuestas de la galería
del dataset en `EXTRAS`. El press plano 0289 se inicia validado para la versión aprobada.
Las propuestas se revisan por fila. Desvincular una asociación deja la fila como faltante
sin eliminar el modelo. Cambiar una asociación la devuelve a pendientes.

Las notas y decisiones se guardan en `revision/validaciones.json`, fuera de Git.
Copia ese archivo para llevarte el progreso. La exportación CSV incluye las 379 filas
y sirve para consultar la revisión. No modifica la lista ni la app.
Si cambia el contenido de los archivos de movimiento, la validación previa se
considera caducada al arrancar. No reordenes el CSV sin migrar las correspondencias.

## Revisión de Titan

Abre [Titan pendientes](http://localhost:8474/index.html#titan) para revisar las filas pendientes de la atleta. Puedes compartir la selección dentro del equipo local con un enlace como [hiperextensión de glúteo en máquina](http://localhost:8474/index.html#titan-fila-283). El botón **Validar y seguir** avanza dentro del filtro.

Los ejercicios que comparten animación conservan notas y decisiones independientes. El catálogo del visor declara las filas correspondientes en `filas`. Si ya existe una asociación de Between Irons, se conserva. Las variantes alternativas de Titan aparecen en **Cambiar modelo**. Los identificadores del lote se calculan sumando 9000 a la fila principal.

## Regenerar las escenas

Desde la raíz del proyecto, con las dependencias de `3D Models/scripts/requirements.txt`, FFmpeg y el modelo `referencias/atleta/Titan/Titan.glb`, ejecuta en Linux con EGL

```bash
export EGL_HEADLESS=1
salida=$(mktemp -d)
python "3D Models/scripts/lote_atleta.py" preview "$salida" 283 284
python "3D Models/scripts/lote_atleta.py" generate "$salida" 283 284
python "3D Models/scripts/lote_atleta.py" publish "$salida"
python "3D Models/scripts/verificar_atleta.py"
```

Omitir los números en `generate` procesa todas las escenas registradas en `SCENES`. La vista previa muestra los dos extremos del ciclo sin el cálculo de sombras. La generación escribe los vídeos, GIF, miniaturas, geometrías, pistas y sombras. La publicación actualiza el índice local y la malla compartida. Reinicia el servidor de revisión al terminar. El hip thrust con barra original se genera por separado con `hip_thrust.py`.

### Revisión de pelvis y manos

La propiedad `articulada` del catálogo selecciona la malla `titan-articulada.js` y la pista de 64 transformaciones. Las escenas anteriores siguen usando `titan-atleta.js` con sus propias pistas. Así se conservan las validaciones anteriores. Usa una carpeta temporal vacía para cada regeneración y pasa solo las filas principales que quieras cambiar. Los medios se copian al visor al ejecutar `publish`.

En el esqueleto revisado los canales 38 a 45 corresponden al equipo. Los canales 46 a 63 añaden las falanges de índice, anular y meñique de ambas manos. Pulgares y dedos medios reutilizan sus canales originales. El ajuste de la pelvis se calcula sobre la malla conectada y respeta las costuras UV.

Para exportar la malla editable en reposo ejecuta `python "3D Models/scripts/exportar_atleta.py"`. El resultado es `referencias/atleta/Titan/Titan-articulada.glb`, sin las pistas de los ejercicios. En Blender cada mano dispone de cinco cadenas de tres falanges.
