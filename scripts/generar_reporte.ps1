$ErrorActionPreference = 'Stop'

$raiz = Split-Path -Parent $PSScriptRoot
$python = Join-Path $raiz 'myvenv/Scripts/python.exe'
$manage = Join-Path $raiz 'manage.py'
$reporte = Join-Path $raiz 'reporte.md'

function Consultar-Tienda {
    param([string[]]$Argumentos)
    # Comprueba el codigo del proceso antes de interpretar la respuesta.
    $salida = & $python -X utf8 $manage tiendactl @Argumentos --json
    $codigo = $LASTEXITCODE
    if ($codigo -ne 0) {
        throw "tiendactl $($Argumentos -join ' ') fallo con codigo $codigo."
    }
    ConvertFrom-Json -InputObject ($salida -join "`n")
}

# Usa UTF-8 al leer la salida de Python, tambien en Windows PowerShell.
$codificacionAnterior = [Console]::OutputEncoding
$preferenciaNativa = $PSNativeCommandUseErrorActionPreference
try {
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $PSNativeCommandUseErrorActionPreference = $false
    $ventas = Consultar-Tienda -Argumentos @('ventas')
    $stock = Consultar-Tienda -Argumentos @('stock', '--umbral', '5')
    $clientes = Consultar-Tienda -Argumentos @('clientes', '--minimo', '2')
}
finally {
    [Console]::OutputEncoding = $codificacionAnterior
    $PSNativeCommandUseErrorActionPreference = $preferenciaNativa
}

# Escribe el archivo solo despues de obtener las tres respuestas.
$contenido = @(
    '# Reporte de la tienda'
    ''
    "## Ventas por categor$([char]0x00ED)a"
    ''
    "| Categor$([char]0x00ED)a | Total (S/) |"
    '| --- | ---: |'
    foreach ($fila in $ventas) {
        '| {0} | {1} |' -f $fila.categoria, $fila.total
    }
    ''
    '## Productos con stock bajo'
    ''
    '| Producto | Stock |'
    '| --- | ---: |'
    foreach ($fila in $stock) {
        '| {0} | {1} |' -f $fila.nombre, $fila.stock
    }
    ''
    '## Clientes frecuentes'
    ''
    '| Cliente | Pedidos pagados |'
    '| --- | ---: |'
    foreach ($fila in $clientes) {
        '| {0} | {1} |' -f $fila.nombre, $fila.pedidos_pagados
    }
)

[System.IO.File]::WriteAllLines($reporte, $contenido, [System.Text.UTF8Encoding]::new($false))
