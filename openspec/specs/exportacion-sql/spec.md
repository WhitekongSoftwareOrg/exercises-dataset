# exportacion-sql Specification

## Purpose
Generar esquemas de tabla y archivos de inserción de los ejercicios para SQL Server, PostgreSQL, MySQL y SQLite desde la página de configuración.

## Requirements

### Requirement: Selección y copia del esquema SQL
El sistema DEBE (MUST) mostrar inicialmente el esquema de SQL Server y permitir seleccionar y copiar la sentencia CREATE TABLE de exercises correspondiente a cualquiera de los cuatro motores disponibles.

#### Scenario: Esquema de PostgreSQL
- **WHEN** Se accede a DB Setup desde la biblioteca y se selecciona PostgreSQL
- **THEN** Se activa su pestaña y aparece una sentencia CREATE TABLE con id como clave primaria, secondary_muscles de tipo JSONB y created_at de tipo TIMESTAMPTZ.

#### Scenario: Copia del esquema seleccionado
- **WHEN** Se pulsa Copy sobre el esquema de SQLite y el navegador permite escribir en el portapapeles
- **THEN** El portapapeles recibe el SQL mostrado y el botón indica temporalmente «Copied!».

### Requirement: Descarga de inserciones por motor
El sistema DEBE (MUST) cargar data/exercises.json al solicitar la primera exportación, reutilizar los datos cargados y descargar un archivo SQL con una transacción y una sentencia INSERT por ejercicio para el motor seleccionado.

#### Scenario: Generación para SQLite
- **WHEN** Se selecciona SQLite y se solicita la generación con el JSON accesible
- **THEN** Se inicia la descarga de exercises_insert_sqlite.sql con 1324 inserciones entre BEGIN y COMMIT.

#### Scenario: Nueva exportación durante la misma sesión
- **WHEN** Tras una exportación correcta se cambia a MySQL y se vuelve a generar el archivo
- **THEN** Se reutiliza la colección ya cargada y se inicia la descarga de exercises_insert_mysql.sql.

### Requirement: Serialización de registros SQL
El sistema DEBE (MUST) exportar los atributos de identificación, clasificación, músculos, imagen, GIF y fecha junto con las instrucciones completas de los códigos en, es, it, tr, ru, zh, hi, pl y ko, serializando los músculos secundarios como JSON y duplicando las comillas simples de los valores textuales.

#### Scenario: Representación de datos multilingües
- **WHEN** Se genera la inserción SQL del ejercicio 0001
- **THEN** La sentencia conserva el identificador 0001, incluye las nueve columnas de instrucciones configuradas y representa hip flexors y lower back como elementos de una matriz JSON.

### Requirement: Formato específico de SQL Server
El sistema DEBE (MUST) generar para SQL Server literales de texto Unicode, delimitadores de transacción y separadores GO entre grupos de 50 inserciones.

#### Scenario: Separación de lotes de inserción
- **WHEN** Se descarga la colección para SQL Server
- **THEN** El archivo exercises_insert_mssql.sql empieza con BEGIN TRANSACTION, utiliza literales con prefijo N y contiene un separador GO tras las primeras 50 inserciones.

### Requirement: Recuperación ante errores de exportación
El sistema DEBE (MUST) deshabilitar la generación mientras procesa la solicitud, informar de un error si falla la carga o generación y volver a habilitar el botón al terminar.

#### Scenario: Colección inaccesible
- **WHEN** La primera solicitud de generación recibe una respuesta HTTP fallida para data/exercises.json
- **THEN** La interfaz muestra «Error generating file.» y permite volver a solicitar la generación.
