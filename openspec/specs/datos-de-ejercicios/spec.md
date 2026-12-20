# datos-de-ejercicios Specification

## Purpose
Proporcionar un conjunto de ejercicios identificables con información anatómica, instrucciones multilingües y referencias a recursos multimedia locales.

## Requirements

### Requirement: Identificación y clasificación de ejercicios
El sistema DEBE (MUST) proporcionar una colección JSON de 1324 ejercicios con identificadores únicos de cuatro dígitos, nombre, categoría, parte corporal, equipamiento, grupo muscular, músculo objetivo, músculos secundarios, atribución y fecha de creación.

#### Scenario: Consulta de un ejercicio por identificador
- **WHEN** Un consumidor lee el registro 0001 de la colección JSON
- **THEN** Obtiene el ejercicio 3/4 sit-up, con categoría waist, equipamiento body weight, objetivo abs y músculos secundarios hip flexors y lower back.

### Requirement: Instrucciones en diez idiomas
El sistema DEBE (MUST) proporcionar para cada ejercicio instrucciones en texto completo y en listas ordenadas de pasos en inglés, español, italiano, turco, ruso, chino, hindi, polaco, coreano y francés.

#### Scenario: Lectura de instrucciones en español
- **WHEN** Un consumidor consulta instructions.es e instruction_steps.es del ejercicio 0001
- **THEN** Obtiene el texto completo en español y una lista de cinco pasos en ese idioma.

### Requirement: Referencias multimedia por ejercicio
El sistema DEBE (MUST) asociar cada ejercicio con una miniatura y una animación GIF locales, conservando el identificador multimedia y, para los ejercicios convertidos a 3D, las rutas del GIF original, del MP4 y del visor interactivo.

#### Scenario: Ejercicio con recursos originales
- **WHEN** Se consulta el registro 0001
- **THEN** Las rutas de imagen y animación corresponden a images/0001-2gPfomN.jpg y videos/0001-2gPfomN.gif.

#### Scenario: Ejercicio con conversión tridimensional
- **WHEN** Se consulta el registro 0032
- **THEN** El GIF preferente es 3D Models/gifs/0032.gif y están disponibles las referencias a videos/0032-ila4NZS.gif, 3D Models/mp4/0032.mp4 y 3D Models/index.html#0032.
