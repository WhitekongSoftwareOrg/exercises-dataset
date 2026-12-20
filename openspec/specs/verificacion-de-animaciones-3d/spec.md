# verificacion-de-animaciones-3d Specification

## Purpose
Comprobar la integridad de los medios generados, la continuidad de los movimientos y los contactos del modelo, y producir informes de revisión.

## Requirements

### Requirement: Integridad de la malla y del catálogo
El sistema DEBE (MUST) comprobar la continuidad de la superficie de los muslos cubierta por el pantalón y rechazar un catálogo que contenga identificadores duplicados.

#### Scenario: Identificador repetido
- **WHEN** El catálogo contiene dos entradas con el mismo identificador
- **THEN** La verificación se interrumpe con el error «Hay IDs duplicados».

#### Scenario: Superficie abierta bajo el pantalón
- **WHEN** La comprobación encuentra una arista de la banda de los muslos con un número de caras incidentes distinto de dos
- **THEN** Se informa de un borde abierto o solapado bajo la pernera.

### Requirement: Validación técnica de recursos multimedia
El sistema DEBE (MUST) comprobar el códec, las dimensiones y la cantidad de fotogramas del MP4, decodificar el vídeo completo, verificar la miniatura y recorrer todos los fotogramas del GIF animado en bucle.

#### Scenario: Cantidad de fotogramas incoherente
- **WHEN** Un vídeo contiene una cantidad de fotogramas diferente de la declarada en el catálogo
- **THEN** La verificación falla para el identificador correspondiente.

#### Scenario: GIF sin animación
- **WHEN** El GIF generado consta de una única imagen estática
- **THEN** La comprobación del recurso falla al exigir una animación en bucle de 360 píxeles de ancho.

### Requirement: Medición del movimiento y fidelidad de la referencia
El sistema DEBE (MUST) comparar las posturas visibles del vídeo y su referencia incrustada con el GIF original, rechazando un cambio visual máximo inferior a 0,25 o una diferencia media máxima de la referencia superior a 10 en la escala de 0 a 255.

#### Scenario: Referencia visual incoherente
- **WHEN** La diferencia media máxima entre el GIF original y la referencia incrustada alcanza 11
- **THEN** La verificación se interrumpe e identifica el ejercicio junto con las medidas obtenidas.

### Requirement: Continuidad angular de las pistas
El sistema DEBE (MUST) medir los giros entre fotogramas consecutivos, incluido el cierre del ciclo, y rechazar pistas con valores angulares no finitos, longitud incorrecta o un giro máximo superior a 30 grados.

#### Scenario: Salto angular al cerrar un ciclo
- **WHEN** La rotación de un hueso entre el último y el primer fotograma alcanza 31 grados
- **THEN** La auditoría devuelve un error de discontinuidad angular asociado al ejercicio.

### Requirement: Comprobación de apoyos y contactos específicos
El sistema DEBE (MUST) aplicar las comprobaciones configuradas por ejercicio sobre agarres, apoyos, trayectorias, deriva de muñecas, orientación de manos e intersecciones entre el cuerpo y el equipo.

#### Scenario: Pérdida de agarre en una máquina
- **WHEN** La distancia máxima entre una palma y su empuñadura supera 2 milímetros en una máquina auditada
- **THEN** La auditoría rechaza el ejercicio e informa de la pérdida de agarre.

#### Scenario: Apoyo incorrecto en la prensa
- **WHEN** Un talón o antepié de 0739 supera la tolerancia de profundidad de 8 milímetros respecto a la plataforma
- **THEN** Se identifica el fotograma y la zona del pie que queda fuera del apoyo.

#### Scenario: Desplazamiento de la mano durante flexiones
- **WHEN** Una muñeca o un nudillo de 0662 se desplaza más de 2 milímetros respecto a su posición inicial
- **THEN** Se rechaza el ciclo indicando el lado cuya mano se desplaza durante el apoyo.

### Requirement: Informe consolidado de comprobación
El sistema DEBE (MUST) producir un archivo CSV con la identificación, el equipo, los fotogramas, las posturas, las palmas confirmadas y las métricas visuales y cinemáticas de los ejercicios verificados.

#### Scenario: Resultado del catálogo completo
- **WHEN** Se completa correctamente la verificación de los 51 elementos del catálogo incluido
- **THEN** Comprobación.csv contiene una fila por ejercicio y el proceso comunica un total de 51 vídeos y 3768 fotogramas verificados.

### Requirement: Localización de intervalos de deformación
El sistema DEBE (MUST) medir por fotograma la compresión y el estiramiento de la superficie visible de tobillos, codos y muñecas, y registrar por orden de gravedad los intervalos que superen el 30 % de acortamiento P5 o el 35 % de estiramiento P95.

#### Scenario: Intervalo con estiramiento elevado
- **WHEN** El estiramiento P95 de un codo supera el 35 % durante varios fotogramas consecutivos
- **THEN** Revisión de deformaciones.csv registra el ejercicio, la zona, los límites del intervalo, el peor fotograma, su tiempo, los porcentajes y las rutas del vídeo y de la referencia.
