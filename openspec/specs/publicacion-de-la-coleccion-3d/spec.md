# publicacion-de-la-coleccion-3d Specification

## Purpose
Coordinar el procesamiento por lotes y sincronizar los recursos tridimensionales verificados con el conjunto de datos y la biblioteca integrada.

## Requirements

### Requirement: Ejecución secuencial del lote
El sistema DEBE (MUST) ejecutar desde el punto de entrada PowerShell la detección de posturas, la generación de medios y la verificación en ese orden, admitir una selección de identificadores y un destino configurables y detener la secuencia ante un fallo.

#### Scenario: Procesamiento de una selección
- **WHEN** Se solicita el lote para los identificadores 0031 y 0032 con un directorio de salida específico
- **THEN** La detección y la generación reciben ambos identificadores y el destino indicado, y después se verifica el catálogo de ese destino.

#### Scenario: Interrupción por fallo de generación
- **WHEN** El generador de medios devuelve un código de error
- **THEN** La secuencia informa del fallo de generación y no inicia la verificación ni la actualización de la colección.

### Requirement: Validación de referencias antes de publicar
El sistema DEBE (MUST) comprobar que la referencia original de cada modelo corresponde al GIF del ejercicio y que existen su GIF original, vídeo, GIF generado, pista y página del visor antes de guardar la actualización.

#### Scenario: Referencia original discordante
- **WHEN** La ruta de origen de un modelo apunta a un GIF diferente del original registrado para su identificador
- **THEN** La actualización se interrumpe con un error de referencia original distinta sin guardar los cambios en la colección.

#### Scenario: Recurso generado ausente
- **WHEN** Falta el MP4 declarado por una entrada del catálogo
- **THEN** La actualización falla indicando el archivo inexistente antes de sustituir los datos publicados.

### Requirement: Sincronización de la biblioteca y el JSON
El sistema DEBE (MUST) actualizar los ejercicios del catálogo 3D conservando su GIF original, asignando el GIF generado como preferente e incorporando las rutas de MP4 y visor tanto en data/exercises.json como en los datos integrados de index.html, sustituyendo únicamente archivos cuyo contenido cambie.

#### Scenario: Publicación en el destino de la colección
- **WHEN** El lote termina correctamente en el directorio original de 3D Models y se actualiza el ejercicio 0032
- **THEN** El JSON y la biblioteca integrada conservan videos/0032-ila4NZS.gif como original y utilizan las mismas rutas del GIF 3D, MP4 y visor de 0032.

#### Scenario: Generación independiente de la colección publicada
- **WHEN** El lote termina correctamente en un directorio distinto del directorio original de 3D Models
- **THEN** El proceso conserva los recursos en el destino de salida y omite la actualización automática de data/exercises.json e index.html.
