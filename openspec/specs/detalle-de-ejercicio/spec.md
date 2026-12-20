# detalle-de-ejercicio Specification

## Purpose
Mostrar la demostración, la información muscular y los pasos de ejecución del ejercicio seleccionado desde la biblioteca.

## Requirements

### Requirement: Ficha multimedia y muscular
El sistema DEBE (MUST) abrir una ficha del ejercicio seleccionado con su nombre, GIF preferente, parte corporal, equipamiento y músculo objetivo, diferenciando los músculos principales y secundarios sin repetir el objetivo entre los secundarios.

#### Scenario: Apertura de la ficha abdominal
- **WHEN** Se pulsa la tarjeta 3/4 sit-up
- **THEN** La ficha muestra su GIF, la parte corporal waist, el equipamiento body weight, abs como músculo principal y hip flexors y lower back como secundarios.

### Requirement: Selección del idioma de los pasos
El sistema DEBE (MUST) mostrar los pasos numerados en el primer idioma disponible del orden configurado y permitir sustituirlos mediante pestañas de los idiomas con instrucciones disponibles.

#### Scenario: Cambio del inglés al español
- **WHEN** Se abre la ficha 0001 y se pulsa la pestaña Español
- **THEN** La pestaña Español queda activa y la lista inicial en inglés se sustituye por cinco pasos numerados en español.

### Requirement: Acceso contextual al modelo 3D
El sistema DEBE (MUST) mostrar un enlace al visor con el identificador del ejercicio cuando existe model_url y ocultarlo para los ejercicios que carecen de modelo.

#### Scenario: Acceso desde un ejercicio convertido
- **WHEN** Se abre la ficha 0032 y se sigue el enlace de modelos 3D
- **THEN** Se abre 3D Models/index.html#0032 con Peso muerto con barra seleccionado.

#### Scenario: Ficha sin modelo asociado
- **WHEN** Se abre la ficha del ejercicio 0001
- **THEN** La ficha no muestra el enlace al visor 3D.

### Requirement: Apertura y cierre de la ficha
El sistema DEBE (MUST) enfocar el botón de cierre al abrir la ficha y permitir cerrarla mediante ese botón, una pulsación sobre el fondo o la tecla Escape, liberando la animación y restaurando el desplazamiento del documento.

#### Scenario: Cierre mediante teclado
- **WHEN** Se pulsa Escape con la ficha abierta
- **THEN** La ficha desaparece, se vacía el origen de su GIF y se conserva la cuadrícula de resultados anterior.
