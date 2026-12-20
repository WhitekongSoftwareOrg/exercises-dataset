# asistencia-de-integracion Specification

## Purpose
Facilitar la preparación de integraciones mediante ejemplos configurables de consumo de una API y textos personalizables para solicitar su implementación.

## Requirements

### Requirement: Navegación por la configuración
El sistema DEBE (MUST) ofrecer enlaces a las secciones de base de datos, integración de API y generación de instrucciones, destacar la sección detectada durante el desplazamiento y proporcionar un enlace de regreso a la biblioteca.

#### Scenario: Acceso a los ejemplos de integración
- **WHEN** Se pulsa el enlace de navegación asociado a api-integration
- **THEN** La página se desplaza a la sección de ejemplos y su enlace queda destacado al entrar en la zona de observación.

### Requirement: Personalización de ejemplos de API
El sistema DEBE (MUST) presentar ejemplos de consulta por identificador, listado paginado y listado filtrado en cURL, JavaScript, Python, C#, Java, PHP y Go, actualizándolos al cambiar el lenguaje o la URL base.

#### Scenario: Ejemplos para un servidor personalizado
- **WHEN** Se selecciona Python y se introduce https://ejemplo.test como URL base
- **THEN** Los tres bloques muestran ejemplos de Python que utilizan https://ejemplo.test como dirección base.

#### Scenario: Restablecimiento de la dirección predeterminada
- **WHEN** Se elimina todo el contenido del campo de URL base
- **THEN** Los ejemplos vuelven a utilizar https://api.yourapp.com.

### Requirement: Copia independiente de ejemplos
El sistema DEBE (MUST) permitir copiar al portapapeles el contenido actual de cada bloque de ejemplo de API de forma independiente y confirmar visualmente la copia correcta.

#### Scenario: Copia de una consulta filtrada
- **WHEN** Se pulsa Copy en el bloque de listado filtrado de JavaScript y el navegador permite la escritura
- **THEN** El portapapeles contiene el ejemplo filtrado con la URL configurada y el botón muestra «Copied!» durante dos segundos.

### Requirement: Composición de instrucciones para generar una API
El sistema DEBE (MUST) componer y permitir copiar un texto de instrucciones que incorpora el esquema del motor seleccionado, los requisitos de la API y los datos del framework elegido entre Express.js, FastAPI, ASP.NET Core, Spring Boot, Laravel y Gin.

#### Scenario: Combinación de FastAPI y SQLite
- **WHEN** Se seleccionan FastAPI y SQLite en la sección de instrucciones
- **THEN** El texto de solo lectura se actualiza con Python, FastAPI, el esquema de SQLite, los paquetes configurados y el comando de inicio correspondiente.

#### Scenario: Copia de las instrucciones personalizadas
- **WHEN** Se pulsa Copy Prompt con permiso de escritura en el portapapeles
- **THEN** Se copia el texto completo de la combinación activa y el botón confirma temporalmente la operación.
