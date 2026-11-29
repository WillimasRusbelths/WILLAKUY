$ErrorActionPreference = 'Stop'
$raiz = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Set-Location $raiz
$nombre = 'willakuy-respaldo-test-' + [guid]::NewGuid().ToString('N').Substring(0, 12)
$clavePrueba = [guid]::NewGuid().ToString('N')
$creado = $false
$variables = @('WILLAKUY_TEST_ADMIN_URL', 'WILLAKUY_PG_CONTAINER', 'WILLAKUY_ENSAYO_PILOTO', 'WILLAKUY_EVIDENCIA_PILOTO')
$anteriores = @{}
foreach ($variable in $variables) {
    $anteriores[$variable] = [Environment]::GetEnvironmentVariable($variable, 'Process')
}
$salida = Join-Path $raiz ('.artifacts/piloto-3-4/' + $nombre)
New-Item -ItemType Directory -Path $salida | Out-Null
try {
    docker run --detach --name $nombre --publish '127.0.0.1::5432' `
        --env "POSTGRES_PASSWORD=$clavePrueba" --env 'POSTGRES_USER=postgres' `
        --env 'POSTGRES_DB=postgres' `
        pgvector/pgvector:0.8.1-pg16@sha256:33198da2828a14c30348d2ccb4750833d5ed9a44c88d840a0e523d7417120337
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el contenedor aislado.' }
    $creado = $true
    $listo = $false
    for ($intento = 0; $intento -lt 30; $intento++) {
        docker exec $nombre pg_isready -U postgres -d postgres *> $null
        if ($LASTEXITCODE -eq 0) { $listo = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $listo) { throw 'PostgreSQL no quedo disponible.' }
    $puertoTexto = docker port $nombre 5432/tcp
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar el puerto.' }
    if ($puertoTexto -notmatch '^127\.0\.0\.1:(\d+)$') { throw 'Puerto inesperado.' }
    $puertoPrueba = $Matches[1]
    $env:WILLAKUY_TEST_ADMIN_URL = "postgresql+psycopg://postgres:${clavePrueba}@127.0.0.1:${puertoPrueba}/postgres"
    $env:WILLAKUY_PG_CONTAINER = $nombre
    $env:WILLAKUY_ENSAYO_PILOTO = '1'
    $env:WILLAKUY_EVIDENCIA_PILOTO = Join-Path $salida 'resultado.json'
    $commit = git rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo obtener el commit base.' }
    $commit | Set-Content -Encoding UTF8 (Join-Path $salida 'commit-base.txt')
    git status --short | Set-Content -Encoding UTF8 (Join-Path $salida 'estado-trabajo.txt')
    Get-FileHash -Algorithm SHA256 tecnologia/infra/tests/test_restauracion_piloto.py, tecnologia/infra/probar_restauracion_piloto.ps1 |
        Format-List | Out-File -Encoding UTF8 (Join-Path $salida 'hashes-prueba.txt')
    python -m pytest tecnologia/infra/tests/test_restauracion_piloto.py -v --tb=short `
        "--junitxml=$(Join-Path $salida 'junit.xml')"
    if ($LASTEXITCODE -ne 0) { throw 'La prueba fallo. Conserva la salida para diagnosticar.' }
    if (-not (Test-Path $env:WILLAKUY_EVIDENCIA_PILOTO)) { throw 'No se genero evidencia: no declarar aprobacion.' }
    Get-Content -Encoding UTF8 $env:WILLAKUY_EVIDENCIA_PILOTO
    Write-Host 'Evidencia local:' $salida
} finally {
    foreach ($variable in $variables) {
        [Environment]::SetEnvironmentVariable($variable, $anteriores[$variable], 'Process')
    }
    if ($creado) {
        docker rm --force --volumes $nombre | Out-Null
        if ($LASTEXITCODE -ne 0) { Write-Warning "No se pudo retirar el contenedor de prueba: $nombre" }
    }
}
