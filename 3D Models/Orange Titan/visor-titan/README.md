# WhiteKong · Visor de ejercicios

Sirve la carpeta dist con `python3 -m http.server 8173 --bind 127.0.0.1 --directory dist`. Abre http://127.0.0.1:8173 en un navegador con WebGL 2 y DecompressionStream.

Para modificar el visor, edita src/app.js, dist/index.html o dist/style.css. Ejecuta `npm ci && npm run build` tras cambiar JavaScript. Genera el documento autónomo con `python3 tools/offline.py visor.html`.

Los tres modelos proceden de las escenas de Orange Titan con la piel oscurecida. Cada JSON describe las cuatro luces, el material y los bloques de geometría comprimidos. El visor interpola posiciones, normales y sombras entre las poses evaluadas en Blender. El curl encadena una repetición por brazo. La elevación y la sentadilla recorren la trayectoria de ida y vuelta.

El gimnasio usa seis vistas panorámicas. La iluminación se aproxima en WebGL con visibilidad por vértice, sombras de contacto y una tabla de color AgX. Las miniaturas son renders de Blender. La geometría del gimnasio queda fuera del visor.
