# Prueba de retopología del hombro

Probé CurioMesh en una copia recortada del hombro izquierdo, con parte del torso y del brazo. Usé /usr/bin/blender (5.3.0) y la extensión local de la carpeta de Blender 5.2. La versión instalada de Blender supera la indicada en la guía de CurioMesh. Ambas herramientas terminaron y escribieron sus informes.

**Decisión para la revisión 25.** Se conserva la malla del visor y se ajusta la superficie en función de la postura. El resultado automático tiene solapes y pliegues incluso después de la reparación. Tampoco crea por sí solo bucles de aristas que sigan la articulación. Si se rehace esta parte para un personaje nuevo, conviene modelar a mano la inserción del pectoral, el pliegue posterior y los anillos del brazo, transferir los pesos y comprobar la elevación completa antes de sustituir la malla.

## CurioMesh

La entrada recortada es [shoulder.obj](shoulder.obj). El [informe de retopología](report.json) cuenta 29.282 caras de origen y 7.409 cuadriláteros en la malla base resultante (100 %). El cambio medido en seis vistas fue del 1,16 % con el perfil ANIMATION y detalle 1,5. El complemento recurrió a Auto al fallar QuadriFlow en una parte.

El control detectó 54 caras defectuosas. Las marcas por clase fueron 5 hacia dentro, 10 plegadas, 7 cruces, 29 solapes, 3 dobladas, 251 estrechas, 632 polos, 21 pinzadas y 3 cóncavas. Algunas marcas se superponen y las últimas cuatro categorías no cuentan como defectos en el veredicto.

## Reparación del OBJ exportado

El exportador aplicó subdivisión al escribir el OBJ. El [análisis de partida](m0.json) cuenta 118.544 caras en ese archivo. La [reparación](m1.json) conservó dos pasadas de ALL y descartó la tercera porque ya no mejoraba el resultado. El total pasó de 1.121 a 72 y luego a 64 caras con problemas.

| Tipo | Antes | Después |
|---|---:|---:|
| Orientación hacia dentro | 141 | 2 |
| Cruces | 582 | 0 |
| Pliegues | 127 | 10 |
| Caras dobladas | 254 | 45 |
| Solapes | 547 | 13 |
| Hundidas, planas o duplicadas | 0 | 0 |

La [mejor copia experimental](fixed1.obj) conserva 117.931 cuadriláteros y 40 triángulos, 117.971 caras en total. El recorte tiene bordes abiertos y carece de esqueleto. Se guarda como prueba local y queda fuera de las animaciones publicadas.
