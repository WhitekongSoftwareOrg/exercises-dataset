[CmdletBinding()]
param(
    [string[]]$Ids,
    [string]$Salida = (Split-Path -Parent $PSScriptRoot),
    [string]$Python = 'python',
    [string]$PythonPose = $Python
)
$ErrorActionPreference = 'Stop'
$opciones = @('--salida', $Salida)
if ($Ids) { $opciones += '--ids'; $opciones += $Ids }
& $PythonPose (Join-Path $PSScriptRoot 'detectar_lote.py') @opciones
if ($LASTEXITCODE) { throw 'Ha fallado la medición de poses.' }
& $Python (Join-Path $PSScriptRoot 'generar_lote.py') @opciones
if ($LASTEXITCODE) { throw 'Ha fallado la generación de vídeos.' }
& $Python (Join-Path $PSScriptRoot 'verificar_lote.py') --salida $Salida
if ($LASTEXITCODE) { throw 'Ha fallado la verificación de vídeo.' }


if ((Resolve-Path -LiteralPath $Salida).Path -eq (Split-Path -Parent $PSScriptRoot)) {
    & $Python (Join-Path $PSScriptRoot 'actualizar_coleccion.py')
    if ($LASTEXITCODE) { throw 'Ha fallado la actualización de la colección.' }
}
