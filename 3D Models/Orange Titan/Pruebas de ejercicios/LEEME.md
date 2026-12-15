# Pruebas de animación con Orange Titan

Los tres clips usan el personaje, la piel, la ropa y las manos de la escena «Orange Titan - Luz escapular / Jalón al pecho» y el escenario «Gimnasio con logo». Cada archivo de Blender contiene la animación editable, la cámara, la iluminación y el material deportivo. Las pruebas son cuadradas, sin audio, a 960 × 960 y 24 fotogramas por segundo.

| ID | Movimiento | Qué revisar | Duración |
|---|---|---|---|
| 0285 | Curl alterno | El brazo izquierdo completa la subida y la bajada. Ambos quedan abajo antes de iniciar el derecho. | 6 s |
| 0334 | Elevación lateral | Ambos brazos suben a la vez. Conviene revisar la altura de los codos y el contorno del hombro. | 3,5 s |
| 0043 | Sentadilla con barra | La barra acompaña al torso. Conviene revisar profundidad, apoyo de pies y pliegues del pantalón. | 4 s |

## Selección y captura

El archivo candidatos.csv conserva diez coincidencias claras con sus filas del catálogo, el ID de cuatro cifras y la ruta al GIF original. Al importar el CSV, usa punto y coma como separador y trata el ID como texto para conservar los ceros iniciales. Se eligieron diez movimientos distintos y se anotaron por separado otras filas que comparten ID.

La carpeta Capturas contiene las mediciones de MediaPipe para los diez ejercicios. Cada JSON identifica el GIF por ruta y SHA-256. En cada dibujo sostenido, body contiene los 33 puntos del cuerpo. Cada punto guarda las tres coordenadas espaciales estimadas, las dos coordenadas normalizadas de imagen y la confianza. Las observaciones de manos pueden quedar vacías cuando se ocultan los dedos.

En las tres pruebas hay dos dibujos sostenidos por GIF. Los demás fotogramas mezclan esos dibujos. Se usaron los extremos para estimar la flexión del codo, la elevación del brazo o el descenso de la pelvis. La profundidad, los agarres, el ritmo y los recorridos intermedios se ajustaron al esqueleto de Orange Titan. En el curl se añadió el reposo bilateral. Las poses de retorno recorren la misma trayectoria en sentido inverso. La cámara es fija para facilitar la revisión.

Referencias de movimiento © Gym visual — https://gymvisual.com/  
Consulta las condiciones de los originales en [NOTICE.md del dataset](https://github.com/WhitekongSoftwareOrg/exercises-dataset/blob/90ca568589549f1d929674ccfe415cc42874a0b8/NOTICE.md).
