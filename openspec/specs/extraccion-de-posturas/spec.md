# extraccion-de-posturas Specification

## Purpose
Obtener y conservar mediciones corporales y de manos de los GIF originales para reconstruir los movimientos de los ejercicios seleccionados.

## Requirements

### Requirement: Selección de referencias y fotogramas
El sistema DEBE (MUST) procesar los identificadores solicitados o la selección configurada, utilizar el GIF original cuando exista y seleccionar las exposiciones de duración superior a 1,5 veces la mínima, recurriendo a todos los fotogramas si no obtiene dos referencias.

#### Scenario: Detección sobre un ejercicio ya convertido
- **WHEN** Se solicita medir el ejercicio 0032 sin una medición reutilizable
- **THEN** Se toma videos/0032-ila4NZS.gif como fuente y se identifican los fotogramas 0 y 6 como posturas de referencia.

### Requirement: Medición corporal y orientación de las manos
El sistema DEBE (MUST) combinar las detecciones corporales de los modelos locales con distintos márgenes y orientaciones, registrar el número de observaciones y guardar los ejes de las manos confirmadas o valores nulos para las manos sin confirmación.

#### Scenario: Medición con una palma confirmada
- **WHEN** Las observaciones de una mano del fotograma 6 de 0298 concuerdan en las versiones reflejada y directa
- **THEN** La postura registra los ejes nudillos y dedos de esa mano y conserva un valor nulo para la otra mano sin confirmación.

#### Scenario: Ausencia de detección corporal
- **WHEN** Ningún detector corporal obtiene una postura para una referencia que debe medirse
- **THEN** La medición se interrumpe con el error «No se detectó el cuerpo».

### Requirement: Persistencia y reutilización de mediciones
El sistema DEBE (MUST) guardar por ejercicio un JSON con fuente, huella SHA-256, duraciones, posturas y versión de medición de manos, omitir la detección si coinciden la huella y la versión 2 y reutilizar las mediciones corporales si solo deben actualizarse las manos y coinciden los índices.

#### Scenario: Reutilización de una medición vigente
- **WHEN** Existe poses/0032.json con la misma huella del GIF de origen y hand_version igual a 2
- **THEN** El procesamiento continúa con el siguiente ejercicio sin volver a medir ni sustituir ese archivo.

#### Scenario: Actualización de la medición de manos
- **WHEN** La huella y los índices de referencia coinciden con el archivo existente pero la versión de manos está desactualizada
- **THEN** Se conservan los datos corporales, se recalculan las observaciones de manos y se guarda la versión 2.
