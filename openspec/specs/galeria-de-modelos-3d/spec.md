# galeria-de-modelos-3d Specification

## Purpose
Explorar los 51 ejercicios tridimensionales, controlar su reproducción interactiva y acceder a las versiones descargables y a sus referencias originales.

## Requirements

### Requirement: Catálogo y filtros por equipo
El sistema DEBE (MUST) mostrar tarjetas con miniatura, título, identificador y grupo, y ofrecer filtros con los recuentos de Todos, Máquinas, Barra, Mancuernas y Peso corporal.

#### Scenario: Exploración por tipo de equipo
- **WHEN** Se abre la galería sin fragmento de URL
- **THEN** Se ofrecen 51 ejercicios en total, repartidos entre 4 de máquinas, 11 de barra, 29 de mancuernas y 7 de peso corporal.

#### Scenario: Selección de máquinas
- **WHEN** Se pulsa el filtro Máquinas
- **THEN** La cuadrícula queda limitada a los cuatro ejercicios de ese grupo y el filtro aparece seleccionado.

### Requirement: Búsqueda normalizada de modelos
El sistema DEBE (MUST) combinar el filtro de equipo con todos los términos de búsqueda sobre el título y el identificador, ignorando mayúsculas y signos diacríticos, e indicar la ausencia de coincidencias.

#### Scenario: Búsqueda sin tilde y por número
- **WHEN** Se selecciona Máquinas y se escribe «extension 0585»
- **THEN** La cuadrícula muestra Extensión de piernas en máquina, con identificador 0585.

#### Scenario: Búsqueda incompatible con el equipo
- **WHEN** Se selecciona Barra y se busca «0585»
- **THEN** La cuadrícula queda vacía y aparece el mensaje «Ningún ejercicio coincide con la búsqueda y el filtro.».

### Requirement: Selección directa mediante fragmentos de URL
El sistema DEBE (MUST) seleccionar el ejercicio indicado por un fragmento de identificador válido, activar su grupo, admitir el fragmento #maquinas y restablecer la búsqueda al cambiar el fragmento.

#### Scenario: Enlace directo a una prensa
- **WHEN** Se abre 3D Models/index.html#0739
- **THEN** Se activa Máquinas y el visor presenta Prensa de piernas a 45 grados con el identificador 0739.

#### Scenario: Navegación al grupo de máquinas
- **WHEN** El fragmento cambia a #maquinas con una búsqueda previa
- **THEN** Se vacía la búsqueda, se activa Máquinas y se selecciona el primer ejercicio de ese grupo.

### Requirement: Reproducción tridimensional del ejercicio
El sistema DEBE (MUST) cargar la malla, los materiales y la pista de movimiento del ejercicio seleccionado y reproducirla en bucle mediante WebGL 2, incorporando su geometría de equipo y sus correcciones específicas cuando estén definidas.

#### Scenario: Animación con máquina específica
- **WHEN** Se selecciona el ejercicio 0739 en un navegador compatible y terminan de cargarse sus recursos
- **THEN** El visor representa al atleta junto a la prensa y reproduce cíclicamente sus 72 fotogramas a la velocidad configurada de 24 fotogramas por segundo.

#### Scenario: Cambio de ejercicio durante la carga
- **WHEN** Se selecciona otro ejercicio antes de que termine de cargar la pista anterior
- **THEN** La respuesta tardía de la selección anterior no sustituye la pista de la selección más reciente.

### Requirement: Control de cámara y reproducción
El sistema DEBE (MUST) permitir girar la vista mediante arrastre o teclas de dirección, modificar el acercamiento con la rueda, restablecer la cámara del ejercicio y pausar o reanudar la animación.

#### Scenario: Inspección de una postura
- **WHEN** Se pulsa Pausar y se arrastra el modelo
- **THEN** La animación permanece en el mismo fotograma mientras cambia el ángulo de visión y el botón pasa a indicar Reproducir.

#### Scenario: Recuperación del encuadre
- **WHEN** Se modifica el acercamiento y la orientación y después se pulsa Restablecer vista
- **THEN** La cámara recupera la orientación inicial del ejercicio y el acercamiento vuelve a su valor inicial.

### Requirement: Modo de vídeo y alternativa ante fallos del visor
El sistema DEBE (MUST) permitir alternar entre el modelo interactivo y el vídeo comparativo en bucle con controles nativos, y presentar el vídeo con un aviso si falla la inicialización o carga tridimensional.

#### Scenario: Cambio manual al vídeo
- **WHEN** Se pulsa Ver vídeo durante la visualización 3D
- **THEN** Aparece el reproductor MP4, se ocultan los controles exclusivos del modelo y se ofrece Girar en 3D para regresar.

#### Scenario: Navegador sin WebGL 2
- **WHEN** La galería intenta inicializar el visor sin disponer de WebGL 2
- **THEN** Se presenta el vídeo comparativo, se oculta el selector de modo y se informa de la indisponibilidad de WebGL 2.

### Requirement: Acceso a los medios de la selección
El sistema DEBE (MUST) actualizar al seleccionar un ejercicio los enlaces de descarga del MP4 y GIF 3D y el enlace de apertura del GIF original.

#### Scenario: Recursos del peso muerto
- **WHEN** Se selecciona Peso muerto con barra
- **THEN** Las descargas apuntan a mp4/0032.mp4 y gifs/0032.gif, y el enlace original apunta a ../videos/0032-ila4NZS.gif.
