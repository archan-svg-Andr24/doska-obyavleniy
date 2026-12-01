<#
    Быстрое развёртывание базы данных и запуск приложения «Доска объявлений».

    Примеры:
        .\deploy_server.ps1                              # только БД
        .\deploy_server.ps1 -StartServer -StartClient    # БД + сервер + клиент
        .\deploy_server.ps1 -SkipDb -StartClient         # только клиент
        .\deploy_server.ps1 -DbHost 127.0.0.1 -Port 5432 -DbName ads_db -DbUser postgres -Password admin777

    Параметры по умолчанию берутся из файла .env каталога Приложение.
#>
[CmdletBinding()]
param(
    [string]$DbHost,
    [int]$Port,
    [string]$DbName,
    [string]$DbUser,
    [string]$Password,
    [string]$DbSchema = 'ads',
    [string]$SqlDir,
    [string]$Psql,
    [string]$Python = 'py',
    [int]$ApiPort = 8000,
    [string]$ApiHost = '0.0.0.0',
    [switch]$SkipDb,
    [switch]$StartServer,
    [switch]$StartClient
)

$ErrorActionPreference = 'Stop'
$appDir = Split-Path -Parent $PSScriptRoot
$projectDir = Split-Path -Parent $appDir
if (-not $SqlDir) {
    $projectSql = Join-Path $projectDir 'База данных'
    $bundledSql = Join-Path $appDir 'database'
    $SqlDir = if (Test-Path -LiteralPath $projectSql) { $projectSql } else { $bundledSql }
}

function Get-DotEnv {
    param([string]$Path)
    $values = @{}
    if (-not (Test-Path -LiteralPath $Path)) { return $values }
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^\s*#' -or $line -notmatch '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') { continue }
        $value = $Matches[2]
        if ($value.Length -ge 2 -and
            (($value.StartsWith('"') -and $value.EndsWith('"')) -or
             ($value.StartsWith("'") -and $value.EndsWith("'")))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        $values[$Matches[1]] = $value
    }
    return $values
}

function Find-Psql {
    param([string]$Explicit)
    if ($Explicit) {
        if (-not (Test-Path -LiteralPath $Explicit)) { throw "Не найден psql: $Explicit" }
        return $Explicit
    }
    $command = Get-Command psql -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    foreach ($root in @('D:\Program Files\PostgreSQL', 'C:\Program Files\PostgreSQL')) {
        if (-not (Test-Path -LiteralPath $root)) { continue }
        $found = Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
            ForEach-Object { Join-Path $_.FullName 'bin\psql.exe' } |
            Where-Object { Test-Path -LiteralPath $_ } |
            Select-Object -First 1
        if ($found) { return $found }
    }
    throw 'psql не найден. Укажите путь параметром -Psql.'
}

$cfg = Get-DotEnv (Join-Path $appDir '.env')
if (-not $DbHost)  { $DbHost  = $cfg['ADS_DB_HOST'] }
if (-not $Port)    { $Port    = [int]$cfg['ADS_DB_PORT'] }
if (-not $DbName)  { $DbName  = $cfg['ADS_DB_NAME'] }
if (-not $DbUser)  { $DbUser  = $cfg['ADS_DB_USER'] }
if (-not $Password){ $Password = $cfg['ADS_DB_PASSWORD'] }

if (-not $DbHost -or -not $Port -or -not $DbName -or -not $DbUser) {
    throw 'Не заданы параметры подключения. Заполните .env или передайте параметры.'
}

Write-Host "Стенд БД: $DbHost`:$Port / $DbName (пользователь $DbUser)"

if (-not $SkipDb) {
    $psqlExe = Find-Psql $Psql
    $env:PGPASSWORD = $Password
    try {
        $common = @('-h', $DbHost, '-p', "$Port", '-U', $DbUser, '-d', $DbName,
                    '-w', '-v', 'ON_ERROR_STOP=1')
        foreach ($file in @('schema.sql', 'seed.sql')) {
            $sqlPath = Join-Path $SqlDir $file
            if (-not (Test-Path -LiteralPath $sqlPath)) { throw "Не найден файл: $sqlPath" }
            Write-Host "Выполняется $file ..."
            & $psqlExe @common -f $sqlPath
            if ($LASTEXITCODE -ne 0) { throw "Ошибка выполнения $file (код $LASTEXITCODE)" }
        }
        $check = "SELECT count(*) FROM information_schema.tables WHERE table_schema = '$DbSchema';"
        $tables = (& $psqlExe @common -t -A -c $check).Trim()
        Write-Host "Схема $DbSchema`: $tables таблиц."
    }
    finally {
        Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    }
}

$pyExe = $Python
if (-not (Get-Command $pyExe -ErrorAction SilentlyContinue)) { $pyExe = 'python' }

if ($StartServer) {
    Write-Host "Запуск API: http://$ApiHost`:$ApiPort/docs"
    $apiArgs = @('-3.13', '-m', 'uvicorn', 'server.main:app', '--host', $ApiHost, '--port', "$ApiPort")
    if ($pyExe -eq 'python') { $apiArgs = @('-m', 'uvicorn', 'server.main:app', '--host', $ApiHost, '--port', "$ApiPort") }
    Start-Process -FilePath $pyExe -ArgumentList $apiArgs -WorkingDirectory $appDir
    Start-Sleep -Seconds 3
}

if ($StartClient) {
    Write-Host 'Запуск клиента PySide6 ...'
    $clientArgs = if ($pyExe -eq 'python') { @('client/main.py') } else { @('-3.13', 'client/main.py') }
    Start-Process -FilePath $pyExe -ArgumentList $clientArgs -WorkingDirectory $appDir
}

Write-Host 'Готово.'
