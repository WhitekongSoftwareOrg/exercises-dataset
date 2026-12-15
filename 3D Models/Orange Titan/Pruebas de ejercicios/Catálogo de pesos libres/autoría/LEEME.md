# Ajustes de los ejercicios

Los ID coinciden con el dataset y con el fragmento de la URL del visor. Las filas y los nombres alternativos están en el CSV de la carpeta superior. Las capturas MediaPipe, sus fotogramas y las huellas SHA-256 de los GIF están en la carpeta poses.

## Animaciones adaptadas al esqueleto

motion.py contiene los recorridos y apoyos de cada familia. rig.py ajusta las proporciones, las articulaciones y el agarre de Orange Titan. props.py contiene las dimensiones de los pesos y bancos. Los datos de raw/neutral conservan el personaje del visor en la postura inicial.

Desde la carpeta Videos, con Python, NumPy, SciPy, Pillow y embreex instalados, vuelve a generar los datos y la sombra del ID que quieras ajustar. Para el press banca con barra se usarían estos comandos.

```bash
autor="Pruebas de ejercicios/Catálogo de pesos libres/autoría"
python "$autor/animate.py" 0025
python "$autor/ground.py" 0025
```

Los ejercicios de `REVIEWED` usan los recorridos de review_motion.py y el ajuste de brazos de anatomy.py. Si editas la malla compartida, regenera primero titan-brazos.bin con `python "$autor/animate.py" brazos` y después los ejercicios de ese conjunto y sus sombras. El disco con dos asas de 0834 requiere Shapely 2.1 o superior.

Las elevaciones frontales (0041, 0834 y 0310), la lateral sentada (0396), la extensión tumbado (0351), el encogimiento (0406), el farmer walk (2133), el press Arnold (2137) y las dos extensiones por encima de la cabeza (0423 y 2188) se generan con animate.py. La tabla BAKED recoge sus duraciones. La corrección de la malla se aplica en front_raise.py después de posar el esqueleto. Cada secuencia guarda 33 poses con sus normales, salvo el press Arnold, que usa 49 para suavizar el giro. En 0423 y 2188, upper_arm.py ajusta la sección del brazo elevado según la flexión del codo y conserva el volumen en la unión con el deltoides. En 0423 se guarda una repetición y el visor la refleja en la segunda mitad para cambiar de brazo. Mantén activado `mirror` en la fila de 0423 de src/catalog.json.

Usa el mismo directorio de muestras para animate.py y ground.py. Puedes asignarlo con `export WK_SAMPLE_DIR=/tmp/muestras-ejercicios`. Las escenas antiguas de Blender de 0351, 0396 y 2188 se conservan como referencia.

En 2188, la referencia es la [demostración inferior con la marca verde](https://www.youtube.com/shorts/AYqg9S5FrUU). La mancuerna permanece vertical. Cada muñeca gira por separado para apoyar la mano bajo el disco superior. En 0351, cada mancuerna acompaña a su mano con las palmas enfrentadas.

En 2133 se genera el ciclo completo de marcha con las muñequeras sujetas a los antebrazos. En 2137, la [referencia del press Arnold](https://www.youtube.com/shorts/AjB-UXErljM?t=5) guía la apertura de los codos y el giro de las palmas. En 2137 y 2188, los vértices compartidos por el torso y el brazo usan la orientación del deltoides como referencia para interpolar el hombro. Mantén la flexión del codo fuera de esa zona para evitar saltos de la malla.

### Correcciones compartidas de la revisión 17

En 0319, 0396 y 2137, `axilla.py` limita la influencia del húmero en las costillas. El pliegue de la axila y la inserción del pectoral se ajustan según la dirección de cada brazo con respecto al tórax. Los dos últimos ejercicios se regeneran con animate.py y ground.py. Para las aperturas se usa incline.py. El pulgar de cada mano mira hacia la cabeza y la palma hacia el interior al cerrar. La prueba de 0319 verifica la orientación de las dos manos y la distancia mínima entre las pesas en las poses guardadas.

Para 0410, animate.py genera titan-0410.bin con los pesos de la rodilla centrados a 0,50 m en reposo y ej-0410.bin con el movimiento. `hip_fold.py` genera pliegue-0410.bin con once niveles de flexión por lado. El visor interpola tanto el desplazamiento del muslo y el pantalón como las normales de la superficie. Desde la revisión 18 la presión en la ingle aumenta con la flexión y se atenúa hacia el exterior del muslo y la rodilla. La prueba de 0410 compara la superficie con la pose del esqueleto y comprueba la distancia entre muslo y abdomen. La corrección desaparece al estirar la rodilla y antes de cambiar de apoyo. Regenera el ejercicio con animate.py y ground.py, y ejecuta supports() de check_shoulders.py para verificar los apoyos con los datos finales del visor.

### Aperturas con mancuernas en banco inclinado (0319)

El visor usa 33 poses. La escena de Blender conserva el banco, el apoyo del tronco, las piernas, las manos y el material. La versión corregida del recorrido y de los deltoides se genera en `incline.py`. El archivo `raw/incline.npz` conserva la conectividad original del cuerpo, sin agrupar vértices cercanos. Si cambias la escena base, vuelve a extraerla con `blender -b "Pruebas de ejercicios/Pesos libres/Blender/0319.blend" --python-exit-code 1 -P "$autor/fly_source.py"`.

Desde Videos, con la variable `autor` definida arriba, regenera la animación y comprueba la superficie que carga el visor.

```bash
export WK_SAMPLE_DIR=/tmp/muestras-ejercicios
python "$autor/incline.py"
python "$autor/ground.py" 0319
python "$autor/check_incline.py"
```

La comprobación decodifica los archivos comprimidos, interpola tres posiciones entre cada par de poses, mide el área de las caras orientadas en sentido contrario a las normales en ambos hombros y comprueba los agarres y el cierre del ciclo.

### Hombros y sentadilla búlgara de la revisión 15

En el press militar con mancuernas (0426) y el remo al mentón con barra (0120), `standing.py` ajusta la elevación de la articulación sin modificar el esqueleto compartido. En ambos ejercicios y en la plancha con remo (0521), `shoulder_fit.py` limita el arrastre de las costillas y conserva la sección del brazo en el sistema de coordenadas del húmero. El press y el remo guardan 33 poses cada uno. La plancha guarda el ciclo completo de 49 poses, con los dos brazos por separado. Deja `mirror` desactivado. En 0120 y 0521 las muñequeras ya están ajustadas en `standing_mesh()`.

En la búlgara con mancuernas (0410), `bulgarian()` en `standing.py` define dos repeticiones por lado y un cambio de pie por el suelo. El ciclo de 18 segundos usa 108 intervalos por lado. Si cambias la duración, actualiza también `src/catalog.json` y los tiempos de las sombras. El apoyo trasero se calcula en la puntera, con el pie y los dedos alineados y el tobillo libre.

Para regenerar las cuatro secuencias desde Videos, con la variable `autor` definida arriba, ejecuta lo siguiente.

```bash
export WK_SAMPLE_DIR=/tmp/muestras-ejercicios
mkdir -p "$WK_SAMPLE_DIR"
for id in 0426 0120 0521 0410; do
    python "$autor/animate.py" "$id" && python "$autor/ground.py" "$id" || break
done
python "$autor/check_shoulders.py"
```

La prueba mide tres secciones de cada brazo con 48 rayos por sección y comprueba la continuidad de las secuencias. En la búlgara comprueba la posición de cada pie y la distancia de la rodilla al suelo. Los datos se leen del mismo directorio de muestras y de los archivos del visor.

### Agarres y apoyos de la revisión 14

`standing.py` define los recorridos y apoyos de los ejercicios de `REVISED`. Para 0447 y 0521, consulta también `review_motion.py`. Los ejercicios 0099 y 0114 comparten titan-zancada.bin con 0054. Los dos presses 0426 y 1457 y la sentadilla 1760 guardan 33 poses de la superficie. Los demás ejercicios ajustados de esta revisión comparten titan-agarres.bin.

Si cambias la malla de agarres, regenera la base con `python "$autor/animate.py" agarres`. Para regenerar los 26 movimientos, sus sombras y las comprobaciones, usa el mismo directorio de muestras en todo el proceso. Desde Videos, con la variable `autor` definida como arriba, ejecuta lo siguiente.

```bash
export WK_SAMPLE_DIR=/tmp/muestras-ejercicios
mkdir -p "$WK_SAMPLE_DIR"
for id in 0027 0031 0042 0064 0095 0099 0114 0120 0285 0294 0313 0336 0380 0410 0413 0417 0426 0431 0437 0447 0521 0574 0846 0851 1457 1760; do
    python "$autor/animate.py" "$id" && python "$autor/ground.py" "$id" || break
done
python "$autor/check_standing.py"
```

### Zancadas con barra (0054)

`lunge.py` define los apoyos, el cambio de pierna y el agarre de la barra. La referencia de movimiento es [Vitar Club desde el segundo 30](https://youtu.be/auxnc7-yOqs?t=30). El ciclo de 16 segundos incluye dos repeticiones por pierna y dos segundos para cada transición. El visor lee la duración en src/catalog.json y las fases de las sombras en 0054.json.

Desde la carpeta Videos, regenera la malla específica y el movimiento con `python "$autor/animate.py" 0054`. Ejecuta después `python "$autor/ground.py" 0054` y `python "$autor/check_lunge.py"`. El último comando comprueba la separación de la barra respecto a la espalda, los apoyos y la elevación del pie en los datos que carga el visor.

## Dorsales y pliegue de rodilla de la revisión 21

En las aperturas planas (0308), `axilla.py` calcula la elevación del brazo en el plano transversal del tórax. Esto mantiene el apoyo del dorsal durante el cierre. La comprobación de `check_incline.py` mide cuatro secciones de ambos costados a lo largo del ciclo.

En el curl martillo inclinado (0320), `seated_knee.py` ajusta la superficie posterior de ambas rodillas en la postura sentada y suaviza la sombra de contacto. Se guarda una base específica `titan-0320.bin` porque la postura de las piernas permanece fija. Tras cambiar la posición del asiento o de los pies, revisa el pliegue de perfil y comprueba las distancias al banco. Los comandos de regeneración de los dos ejercicios figuran a continuación.

## Aperturas y curls de la revisión 19

Las aperturas en banco plano (0308) usan la malla original de Blender y el mismo agarre que 0319. El curl araña (0454) comparte la barra y el agarre de 0447. En 0320, el asiento, el respaldo y los soportes siguen la postura del cuerpo en `review_motion.py`. En el curl femoral (0339), `prone_curl.py` orienta los pies según la inclinación de las tibias y coloca el peso entre los arcos de los pies al extraer 33 poses de la escena. Los cambios se aplican al exportar. Los archivos Blender originales se conservan.

Desde Videos, usa el mismo directorio temporal para los siguientes pasos. La extracción de 0308 con Blender solo se necesita si se modifica su escena de origen.

```bash
autor="Pruebas de ejercicios/Catálogo de pesos libres/autoría"
export WK_SAMPLE_DIR=/tmp/muestras-ejercicios
blender -b "Pruebas de ejercicios/Pesos libres/Blender/0308.blend" --python-exit-code 1 -P "$autor/fly_source.py"
python "$autor/incline.py" 0308
blender -b "Pruebas de ejercicios/Pesos libres/Blender/0339.blend" --python-exit-code 1 -P "$autor/extract.py"
python "$autor/pack_auth.py" 0339
python "$autor/animate.py" 0320
python "$autor/animate.py" 0454
for id in 0308 0339 0320 0454; do python "$autor/ground.py" "$id" || break; done
python "$autor/check_bench.py"
```

## Animaciones procedentes de escenas editables

Las pruebas 0043 y 0334 mantienen la geometría del visor original. Las animaciones de 17 poses proceden de los archivos Blender de la carpeta Pesos libres. Para actualizar una de estas últimas, abre y edita su archivo Blender. Después extrae la geometría animada, comprímela y calcula sus sombras.

```bash
autor="Pruebas de ejercicios/Catálogo de pesos libres/autoría"
blender -b "Pruebas de ejercicios/Pesos libres/Blender/0315.blend" --python-exit-code 1 -P "$autor/extract.py"
python "$autor/pack_auth.py" 0315
python "$autor/ground.py" 0315
```

Para la patada 0333, añade `-- --arm-volume` al comando de Blender y ejecuta `python "$autor/restore_arm_volume.py" ID` justo después de extraer la escena. El ajuste usa el cuerpo en reposo guardado en raw/neutral/bind.npz. Continúa con pack_auth.py y ground.py.

El visor local usa visor-pesos-libres/dist. La copia autónoma se regenera con tools/offline.py, pasando la ruta del HTML de salida. Publicar una revisión actualiza el sitio privado por separado.

Para verificar las ocho secuencias de mancuernas 0310, 0351, 0396, 0406, 0423, 2133, 2137 y 2188, ejecuta `python "$autor/check_arms.py"` con el mismo WK_SAMPLE_DIR tras generarlas. Se comprueban las poses, las muñequeras, los centros de agarre y la separación de las pesas respecto a los vértices del tronco, las piernas y la cabeza.

## 0323 · Elevación unilateral en banco inclinado

La revisión 22 conserva el recorrido, el apoyo y las tres repeticiones por lado. Al generar 0323, lateral_raise.py corrige la unión del deltoides con el brazo activo en el espacio del húmero. El visor interpola deltoides-0323.bin con las mismas muestras de subida y bajada que el esqueleto. Vuelve a ejecutar animate.py y ground.py para 0323 si ajustas la zona. Se han comprobado las dos mallas exportadas en 49 posiciones por lado, incluidas las interpolaciones entre fotogramas.

## 0320 · Cintura en el curl martillo inclinado

La revisión 23 usa seated_waist.py después de la corrección de las rodillas. La parte delantera del pantalón sigue una curva desde el muslo hasta la cintura. El suavizado comparte los vértices de las costuras y conserva el borde de la tela. Esta corrección se guarda en titan-0320.bin. Para regenerarla ejecuta animate.py 0320 y ground.py 0320, y comprueba la postura con `python -c "from check_bench import bench; bench('0320')"` desde la carpeta Videos con autoría en PYTHONPATH.

## Revisión 24 · Presses, remos y sentadillas

press_paths.py define los arcos de hombros, codos y manos para 2137, 1457, 0426, 0405, 0060, 1748, 0047, 0314, 0289 y 0437. El remo 0292 usa también supported_row.py y requiere PyMCubes 0.1.6 para generar la mano de apoyo. El visor refleja la serie completa, banco y sombras incluidos, tras las tres repeticiones. standing.py resuelve 0574, 0851 y la postura compartida de 0099 y 0410.

Se usaron como referencias visuales los vídeos de [press francés](https://www.youtube.com/shorts/L3bEz-vcdGU), [inclinado con mancuernas](https://www.youtube.com/shorts/-zbesyTNztQ), [inclinado con barra](https://www.youtube.com/shorts/HboHdKXrYG8), [militar con barra](https://www.youtube.com/shorts/jpi8pC95ubY), [militar con mancuernas](https://www.youtube.com/shorts/DdITN8U-kFI), [plano con mancuernas](https://www.youtube.com/shorts/IZYddBcNmws) y [remo a una mano](https://www.youtube.com/shorts/qTOaWaCxB8U). Las trayectorias se ajustaron a las medidas de Titan.

Genera los ID con animate.py y ground.py como en el ejemplo anterior. Ejecuta check_presses.py con el mismo WK_SAMPLE_DIR y después node visor-pesos-libres/tools/check-series.mjs desde Videos. Las secuencias simétricas guardan un solo sentido del recorrido. El visor reconstruye el regreso incluyendo normales y sombras. Para las ocho secuencias previas compactadas, pack_auth.py exige igualdad exacta de los fotogramas antes de eliminar los duplicados.

## Revisión 25 · Hombros, axilas y torso

shoulder_surface.py separa el desplazamiento del costado y el volumen del brazo en coordenadas del torso. En 2137, 1457, 0426 y 0405 ajusta las secciones del brazo mientras se eleva. En 0047, 0314 y 0289 recoge el pliegue axilar. En 0574 y 0454 se exportan correcciones sincronizadas con el esqueleto a deltoides-ID.bin. La búlgara con barra 0099 lleva la corrección en su propia malla de torso, conserva los apoyos y comparte la corrección del muslo con 0410.

Para las aperturas 0319 se emplea el mismo barrido horizontal que en 0308. El curl inclinado 0315 conserva los índices de la malla de Blender. La extracción activa la reparación de triángulos con clean_curl.py al empaquetar el modelo. Para regenerarlo, ejecuta la secuencia completa de extracción y empaquetado descrita arriba.

Con el mismo WK_SAMPLE_DIR de las exportaciones, ejecuta check_shoulder_surface.py. Revisa ambos brazos en cortes a 100, 132 y 160 mm del hombro, los apoyos, las posiciones de las cargas y el cierre de las aperturas. El ensayo local de CurioMesh y sus límites están en [el informe](../Prueba%20de%20retopolog%C3%ADa%2025/Informe.md).

## Revisión 26 · Banco Scott y extensiones tras nuca

En 1627 y 0372, extract.py conserva la geometría del cuerpo y de las manos. El empaquetado con pack_auth.py aplica clean_curl.py una vez por extracción, con una zona común a todas las poses. Ejecuta ground.py después de empaquetar cada ejercicio. Con el mismo WK_SAMPLE_DIR, check_scott.py comprueba el torso y los pliegues cercanos a los brazos en los datos del visor, con tres pasos intermedios entre poses.

En 0423 la palma apunta hacia dentro. El visor refleja el agarre junto con el cuerpo al cambiar de brazo. En 2188, plate_grip.py sustituye los puños por dos palmas abiertas bajo el disco superior. Los dedos siguen la carga y la base de las manos acompaña a las muñequeras. Para regenerar ambos ejercicios usa animate.py y ground.py con PyMCubes 0.1.6. Desde Videos con autoría en PYTHONPATH, ejecuta `python -c "from check_arms import check; check('0423'); check('2188')"` para verificar el giro, los apoyos y las distancias al cuerpo.
