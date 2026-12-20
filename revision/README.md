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
