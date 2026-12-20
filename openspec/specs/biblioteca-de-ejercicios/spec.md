# biblioteca-de-ejercicios Specification

## Purpose
Permitir la exploración del catálogo integrado mediante tarjetas, búsqueda textual, filtros combinables y carga progresiva de resultados.

## Requirements

### Requirement: Presentación inicial del catálogo
El sistema DEBE (MUST) cargar los ejercicios integrados en la página, mostrar el recuento total y presentar inicialmente hasta 60 tarjetas con miniatura, nombre, categoría y equipamiento.

#### Scenario: Apertura de la biblioteca
- **WHEN** Se abre index.html sin criterios de búsqueda
- **THEN** La biblioteca muestra un total de 1324 ejercicios y genera las primeras 60 tarjetas del catálogo.

### Requirement: Carga progresiva de tarjetas
El sistema DEBE (MUST) añadir grupos sucesivos de hasta 60 resultados al alcanzar la zona de carga y ocultar el indicador al agotar las coincidencias.

#### Scenario: Desplazamiento por el catálogo completo
- **WHEN** La zona de carga entra en el área de observación después de mostrar los primeros 60 ejercicios
- **THEN** Se añaden las tarjetas de los siguientes 60 ejercicios sin sustituir las anteriores.

#### Scenario: Último grupo de resultados
- **WHEN** Se alcanza la zona de carga tras visualizar 1320 ejercicios sin filtros
- **THEN** Se añaden los cuatro ejercicios restantes y desaparece el indicador de carga.

### Requirement: Búsqueda textual por atributos
El sistema DEBE (MUST) buscar coincidencias parciales en el nombre, la categoría, el músculo objetivo, el equipamiento y el grupo muscular, ignorando mayúsculas y espacios exteriores tras 250 milisegundos sin cambios.

#### Scenario: Búsqueda con mayúsculas y espacios
- **WHEN** Se introduce « BARBELL DEADLIFT » y transcurren 250 milisegundos sin cambios
- **THEN** Los resultados incluyen barbell deadlift y se limitan a registros cuyo índice textual contiene la expresión normalizada.

#### Scenario: Búsqueda sin coincidencias
- **WHEN** Se introduce «zzzinexistente999» y finaliza el intervalo de búsqueda
- **THEN** La cuadrícula muestra «No exercises found», el recuento indica cero coincidencias y el indicador de carga queda oculto.

### Requirement: Filtrado simultáneo por clasificación
El sistema DEBE (MUST) ofrecer opciones únicas y ordenadas de categoría, equipamiento y músculo objetivo, aceptar varias opciones por grupo y exigir que cada resultado satisfaga la búsqueda y todos los grupos activos.

#### Scenario: Alternativas dentro de un filtro
- **WHEN** Se seleccionan las categorías upper arms y upper legs junto con el equipamiento barbell y el objetivo biceps
- **THEN** Se muestran únicamente ejercicios de cualquiera de las dos categorías que utilizan barbell y tienen biceps como objetivo, incluido barbell curl.

#### Scenario: Cambio de criterios después de desplazarse
- **WHEN** Se activa un filtro después de cargar varias páginas de ejercicios
- **THEN** La cuadrícula vuelve al primer grupo de coincidencias y el recuento refleja el nuevo total filtrado.

### Requirement: Retirada de criterios activos
El sistema DEBE (MUST) permitir retirar filtros mediante sus opciones o etiquetas activas, borrar únicamente la búsqueda y restablecer conjuntamente la búsqueda y los filtros mediante Clear all.

#### Scenario: Eliminación individual de una etiqueta
- **WHEN** Se elimina la etiqueta barbell mientras permanece activa la categoría upper arms
- **THEN** La opción barbell queda desactivada y los resultados siguen restringidos a upper arms.

#### Scenario: Limpieza de búsqueda conservando filtros
- **WHEN** Se pulsa el botón de borrar búsqueda con texto y filtros activos
- **THEN** El campo queda vacío y los resultados conservan las restricciones de los filtros.

#### Scenario: Restablecimiento completo
- **WHEN** Se pulsa Clear all con una búsqueda y al menos un filtro activo
- **THEN** Desaparecen las etiquetas y la selección de opciones, se vacía la búsqueda y vuelve a mostrarse el catálogo completo.

### Requirement: Previsualización animada de tarjetas
El sistema DEBE (MUST) mostrar la miniatura de cada ejercicio y cargar su GIF preferente al pasar el puntero por primera vez sobre la tarjeta, recuperando la miniatura al retirar el puntero.

#### Scenario: Previsualización de un ejercicio convertido
- **WHEN** Se pasa el puntero sobre la tarjeta barbell deadlift
- **THEN** La tarjeta muestra la animación 3D Models/gifs/0032.gif en lugar de la miniatura mientras permanece el puntero sobre ella.

### Requirement: Adaptación de la biblioteca a pantallas pequeñas
El sistema DEBE (MUST) situar los filtros encima de los resultados en pantallas de hasta 768 píxeles de ancho y distribuir las tarjetas en dos columnas en pantallas de hasta 480 píxeles.

#### Scenario: Consulta desde una pantalla estrecha
- **WHEN** La biblioteca se presenta en una ventana de 390 píxeles de ancho
- **THEN** Los filtros aparecen en el panel superior y las tarjetas se distribuyen en dos columnas.
