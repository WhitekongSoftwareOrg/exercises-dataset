# generacion-de-animaciones-3d Specification

## Purpose
Preparar el modelo articulado, reconstruir ciclos de movimiento y producir los recursos gráficos, vídeos y animaciones de la colección tridimensional.

## Requirements

### Requirement: Preparación de la malla articulada
El sistema DEBE (MUST) empaquetar el cuerpo, el pantalón, las posiciones de reposo y las influencias de los huesos en una malla comprimida con superficies trianguladas, normales, coordenadas de textura y cuatro pesos normalizados por vértice.

#### Scenario: Empaquetado con los recursos predeterminados
- **WHEN** Se prepara el modelo con las superficies, pesos y huesos incluidos en assets/mesh
- **THEN** Se genera assets/modelo.npz con la geometría combinada, el indicador de tejido, los índices de huesos y sus pesos normalizados.

### Requirement: Reconstrucción temporal de movimientos
El sistema DEBE (MUST) reconstruir ciclos de movimiento a 24 fotogramas por segundo según las duraciones de referencia y aplicar los perfiles de movimiento y agarre correspondientes a los ejercicios medidos.

#### Scenario: Ciclo de tres segundos
- **WHEN** Se genera 0298 a partir de sus posturas y duraciones originales de 3000 milisegundos
- **THEN** Se obtiene una pista de 72 fotogramas con el movimiento de los brazos y las orientaciones de agarre correspondientes.

#### Scenario: Movimiento inválido
- **WHEN** La secuencia calculada contiene valores no finitos o una variación de rotación inferior al mínimo configurado
- **THEN** La generación del ejercicio se interrumpe con un error que identifica el ejercicio sin movimiento.

### Requirement: Adaptación de acciones archivadas
El sistema DEBE (MUST) utilizar las acciones archivadas de peso muerto, sentadilla con barra y flexiones, sincronizarlas con las referencias del GIF y calcular los agarres de barra o los apoyos de manos correspondientes.

#### Scenario: Sentadilla con barra sobre la espalda
- **WHEN** Se genera la animación 0043 desde su acción archivada
- **THEN** La pista conserva el movimiento inferior de la acción y sitúa los brazos y la barra respecto al tórax.

#### Scenario: Apoyos en las flexiones
- **WHEN** Se genera la animación 0662
- **THEN** Las transformaciones mantienen ambas manos apoyadas en posiciones fijas durante el ciclo.

### Requirement: Animación coordinada del equipo
El sistema DEBE (MUST) incorporar los accesorios correspondientes al ejercicio y sincronizar las partes móviles de las máquinas 0585, 0576, 0198 y 0739 con los movimientos y apoyos del modelo.

#### Scenario: Movimiento de la polea alta
- **WHEN** Se genera el ciclo del ejercicio 0198
- **THEN** La barra desciende mientras la carga asciende la misma distancia y las manos siguen los agarres.

#### Scenario: Movimiento de la prensa
- **WHEN** Se genera el ejercicio 0739
- **THEN** El carro se desplaza sobre la guía inclinada y las piernas se posicionan respecto a la plataforma móvil.

### Requirement: Correcciones localizadas de superficie
El sistema DEBE (MUST) generar y aplicar correcciones de posición y normales de la malla en los ejercicios 0109, 0043 y 0662, conservándolas como recursos independientes asociados a cada pista.

#### Scenario: Corrección de la extensión sobre la cabeza
- **WHEN** Se procesa el ejercicio 0109
- **THEN** Se renderiza la superficie corregida y se genera visor/ajuste-0109.js, referenciado por la entrada correspondiente del catálogo.

### Requirement: Producción de vídeo, GIF y miniatura
El sistema DEBE (MUST) generar por ejercicio un MP4 H.264 de 2280 por 1440 píxeles con el modelo y el GIF original sincronizados, un GIF en bucle de 360 píxeles de ancho con la vista del modelo y una miniatura JPEG de 765 por 720 píxeles.

#### Scenario: Exportación del peso muerto
- **WHEN** Finaliza el procesamiento gráfico del ejercicio 0032
- **THEN** Se producen mp4/0032.mp4 con el panel de referencia original, gifs/0032.gif con la animación del modelo y visor/0032.jpg con su vista previa.

### Requirement: Empaquetado y actualización incremental de la galería
El sistema DEBE (MUST) generar los recursos compartidos del visor, empaquetar las pistas comprimidas por identificador y actualizar el catálogo conservando las entradas existentes que no formen parte de la selección procesada.

#### Scenario: Regeneración de un único ejercicio
- **WHEN** Se procesa únicamente 0032 en una salida que contiene otros ejercicios
- **THEN** Se actualizan su pista y su entrada con título, grupo, rutas, cámara, velocidad y número de fotogramas, conservando los demás registros del catálogo.

#### Scenario: Generación en un destino diferente
- **WHEN** Se completa la generación en un directorio de salida distinto del directorio original
- **THEN** El destino recibe también index.html, visor.js y galeria.css para presentar los recursos generados.
