# Orange Titan · 72 ejercicios en 3D

[Catálogo por ID y versiones del jalón](CATALOGO.md) · [Índice JSON](../../data/orange-titan.json) · [Guía de edición](Pruebas%20de%20ejercicios/Cat%C3%A1logo%20de%20pesos%20libres/autor%C3%ADa/LEEME.md)

Los 72 movimientos corresponden a fichas existentes del dataset. Hay 23 con vídeo y 49 con animación interactiva sin MP4 propio. Las variantes de una escena conservan el mismo ID.

![Jalón al pecho en el visor](visor-jalon/Vista%20del%20visor.png)

## Cómo verlos

Desde la raíz del repositorio, ejecuta el siguiente comando y abre una de las direcciones de la tabla en un navegador con WebGL 2 y DecompressionStream.

```sh
python3 -m http.server 8173 --bind 127.0.0.1 --directory "3D Models/Orange Titan"
```

| Visor | Contenido |
|---|---|
| [Pesos libres](http://127.0.0.1:8173/visor-pesos-libres/dist/) | 71 movimientos y 92 entradas de la aplicación. Busca por nombre, fila o ID. Añade `#0319` a la dirección para abrir las aperturas inclinadas. |
| [Jalón al pecho](http://127.0.0.1:8173/visor-jalon/dist/) | Versión sin marca con voz, música, subtítulos y controles de cámara. También se puede abrir directamente [el HTML autónomo](visor-jalon/Jal%C3%B3n%20al%20pecho%203D.html) tras descargarlo. |
| [Modelos GLB](http://127.0.0.1:8173/Pruebas%20de%20ejercicios/Pesos%20libres/Visor.html) | 20 exportaciones originales con acceso al vídeo y al archivo Blender. |
| [Primeras pruebas](http://127.0.0.1:8173/visor-titan/dist/) | Curl alterno, elevación lateral y sentadilla. |

## Proyectos y versiones

- **Jalón al pecho · 0150.** Se ha asociado al jalón en polea con barra por el tipo de máquina y el recorrido al pecho. La versión principal es [Sin marca](Jal%C3%B3n%20al%20pecho%20-%20Sin%20marca/). Las otras 12 carpetas documentan el montaje, la narración y los cambios de anatomía e iluminación.
- **Escenario y máquina.** [Gimnasio](Gimnasio/) contiene las dos salas con y sin logotipo. [Jalon](Jalon/) contiene la máquina y sus vistas.
- **Pesos libres.** Las [20 escenas editables](Pruebas%20de%20ejercicios/Pesos%20libres/Blender/) y sus exportaciones son versiones de trabajo. El visor de 71 ejercicios incorpora correcciones posteriores. El [directorio de autoría](Pruebas%20de%20ejercicios/Cat%C3%A1logo%20de%20pesos%20libres/) conserva poses, herramientas, revisiones y una prueba de retopología. En esas instrucciones, la carpeta de partida denominada Videos corresponde a este directorio.
- **Pruebas iniciales.** Los [tres prototipos](Pruebas%20de%20ejercicios/LEEME.md) incluyen escenas originales, adaptaciones para el visor y la variante de piel cobriza. El curl 0285 también tiene una exportación de pesos libres.

En total hay 45 archivos Blender (44 contenidos distintos), 20 GLB y 46 MP4, incluidos montajes, detalles y comparaciones. Para generar el HTML autónomo de pesos libres, sigue las [instrucciones del visor](visor-pesos-libres/README.md).

## Integración

Une `data/orange-titan.json` con `data/exercises.json` mediante el campo de texto `id`, conservando los ceros iniciales. Las rutas parten de la raíz del repositorio. `viewer` abre la animación actual y `versions` enumera las escenas con vídeo, con la principal en primer lugar. Una lista vacía indica que el movimiento solo se distribuye en el visor. El campo `rows` se refiere a las filas del catálogo de la aplicación.

Ejecuta `python3 catalogo.py` desde esta carpeta para comprobar las referencias y regenerar el índice y la tabla. Los GIF de referencia son © Gym visual — https://gymvisual.com/. Consulta [las condiciones de uso](../../NOTICE.md) y los avisos incluidos con cada visor.
