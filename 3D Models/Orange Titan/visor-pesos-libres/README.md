# WhiteKong · Pesos libres

Visor 3D de 71 movimientos y 92 filas del catálogo de la aplicación. La búsqueda admite nombres alternativos, filas e ID. El fragmento de la URL abre el ejercicio seleccionado.

Sirve la carpeta dist mediante `python3 -m http.server 8173 --bind 127.0.0.1 --directory dist`. El navegador necesita WebGL 2 y DecompressionStream. El botón «Ver GIF» muestra la referencia original acreditada a Gym visual.

src/catalog.json contiene la lista de ejercicios. Tras editar el JavaScript, ejecuta `npm ci && npm run build`. Para generar un único HTML con los recursos incluidos usa `python3 tools/offline.py visor.html`.

Las poses y las herramientas de corrección están en la carpeta local Pruebas de ejercicios/Catálogo de pesos libres. El visor limita a tres las animaciones conservadas en memoria.

## Series por lado

El reloj de reproducción de `src/series.js` agrupa tres repeticiones por lado. Las duraciones de `src/catalog.json` siguen describiendo las animaciones de origen. El visor usa la duración de la serie tanto para el contador como para la barra de tiempo, y envía la misma posición al modelo y a las sombras.

En 0410, 0099 y 0054 se repite el primer movimiento antes de reproducir el que lleva al cambio de pierna. En 0064 las dos manos vuelven al agarre entre remos. Las poses independientes de 0423, 0323, 0333, 0372 y 0292 se enlazan mediante un fundido de 1,2 segundos. El resto del catálogo conserva su reproducción original.

Ejecuta `node tools/check-series.mjs` para comprobar los dos lados, las repeticiones, el cierre del ciclo y las seis flexiones de cada sentadilla búlgara (0410 y 0099).
