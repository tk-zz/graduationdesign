param(
  [ValidateSet('start', 'stop', 'status')]
  [string]$Action = 'start'
)

$ErrorActionPreference = 'Stop'

$mysqlHome = if ($env:MYSQL_HOME) { $env:MYSQL_HOME } else { 'C:\Program Files\MySQL\MySQL Server 8.0' }
$mysql = Join-Path $mysqlHome 'bin\mysql.exe'
$mysqlAdmin = Join-Path $mysqlHome 'bin\mysqladmin.exe'
$mysqld = Join-Path $mysqlHome 'bin\mysqld.exe'

if (-not (Test-Path $mysqld)) {
  throw "MySQL 8 未安装：$mysqlHome。请设置 MYSQL_HOME 或安装 MySQL Server 8.0。"
}

$backendRoot = Split-Path $PSScriptRoot -Parent
$dataRoot = Join-Path $backendRoot 'data'
$dataDir = Join-Path $dataRoot 'mysql-local'
$rootCnf = Join-Path $dataRoot 'mysql-local-root.cnf'
$stdoutLog = Join-Path $dataRoot 'mysql-local.stdout.log'
$stderrLog = Join-Path $dataRoot 'mysql-local.error.log'
$pidFile = Join-Path $dataRoot 'mysql-local.pid'
$startedMarker = Join-Path $dataDir '.started'
$port = 3307

function Test-Listening {
  return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

function Initialize-DataDir {
  if (Test-Path (Join-Path $dataDir 'mysql.ibd')) {
    return
  }
  if (Test-Path $dataDir) {
    Remove-Item -LiteralPath $dataDir -Recurse -Force
  }
  New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
  Write-Host '初始化项目专用 MySQL 数据目录…'
  & $mysqld --no-defaults --initialize-insecure --basedir="$mysqlHome" --datadir="$dataDir" --console
  if ($LASTEXITCODE -ne 0) {
    throw '临时 MySQL 实例初始化失败。'
  }
  # MySQL 8.0.44 在 Windows 上初始化后首次启动时可能误报 undo_001 已存在。
  Get-ChildItem -LiteralPath $dataDir -Filter 'undo*' -Force -ErrorAction SilentlyContinue | Remove-Item -Force
}

function Start-LocalMySQL {
  if (Test-Listening) {
    Write-Host "项目专用 MySQL 已在 127.0.0.1:$port 运行。"
    return
  }

  Initialize-DataDir
  if (-not (Test-Path $startedMarker)) {
    Get-ChildItem -LiteralPath $dataDir -Filter 'undo*' -Force -ErrorAction SilentlyContinue | Remove-Item -Force
  }

  Remove-Item -LiteralPath $stdoutLog, $stderrLog -Force -ErrorAction SilentlyContinue
  $argLine = '--no-defaults --basedir="' + $mysqlHome + '" --datadir="' + $dataDir + '" --port=' + $port + ' --bind-address=127.0.0.1 --mysqlx=0 --skip-log-bin --console'
  $server = Start-Process -FilePath $mysqld -ArgumentList $argLine -WorkingDirectory $dataDir -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog -WindowStyle Hidden -PassThru
  $server.Id | Set-Content -LiteralPath $pidFile -Encoding ASCII

  $deadline = (Get-Date).AddSeconds(60)
  while (-not (Test-Listening) -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
  }
  if (-not (Test-Listening)) {
    if (Test-Path $stderrLog) { Get-Content -LiteralPath $stderrLog -Tail 30 }
    throw "项目专用 MySQL 启动失败，端口 $port 未监听。"
  }
  New-Item -ItemType File -Path $startedMarker -Force | Out-Null

  Ensure-Databases
  Write-Host "项目专用 MySQL 已启动：127.0.0.1:$port"
  Write-Host '数据库：tide / tide_test；应用账号：tide / tide'
  Write-Host "root 凭据文件：$rootCnf（本地文件，不入 Git）"
}

function Invoke-SetupSql {
  param(
    [string]$Sql,
    [string]$DefaultsFile
  )
  if ($DefaultsFile) {
    $Sql | & $mysql "--defaults-extra-file=$DefaultsFile" --default-character-set=utf8mb4
  } else {
    $Sql | & $mysql --protocol=tcp --host=127.0.0.1 --port=$port -uroot --connect-timeout=10 --default-character-set=utf8mb4
  }
  if ($LASTEXITCODE -ne 0) {
    throw '初始化项目专用 MySQL 数据库/用户失败。'
  }
}

function Ensure-Databases {
  $setupSql = @"
CREATE DATABASE IF NOT EXISTS tide CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS tide_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'tide'@'%' IDENTIFIED BY 'tide';
ALTER USER 'tide'@'%' IDENTIFIED BY 'tide';
GRANT ALL PRIVILEGES ON tide.* TO 'tide'@'%';
GRANT ALL PRIVILEGES ON tide_test.* TO 'tide'@'%';
CREATE USER IF NOT EXISTS 'tide'@'localhost' IDENTIFIED BY 'tide';
ALTER USER 'tide'@'localhost' IDENTIFIED BY 'tide';
GRANT ALL PRIVILEGES ON tide.* TO 'tide'@'localhost';
GRANT ALL PRIVILEGES ON tide_test.* TO 'tide'@'localhost';
FLUSH PRIVILEGES;
"@

  if (Test-Path $rootCnf) {
    Invoke-SetupSql -Sql $setupSql -DefaultsFile $rootCnf
    return
  }

  $rootPassword = ([guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')).Substring(0, 32)
  $firstSql = $setupSql + "`nALTER USER 'root'@'localhost' IDENTIFIED BY '$rootPassword';`nFLUSH PRIVILEGES;`n"
  Invoke-SetupSql -Sql $firstSql
  $cnf = @"
[client]
host=127.0.0.1
port=$port
protocol=tcp
user=root
password=$rootPassword
"@
  Set-Content -LiteralPath $rootCnf -Value $cnf -Encoding ASCII
}

function Stop-LocalMySQL {
  if (-not (Test-Listening)) {
    Write-Host "项目专用 MySQL 未运行。"
    return
  }
  if (-not (Test-Path $rootCnf)) {
    throw "缺少 root 凭据文件：$rootCnf，无法安全关闭实例。"
  }
  & $mysqlAdmin "--defaults-extra-file=$rootCnf" shutdown
  if ($LASTEXITCODE -ne 0) {
    throw '项目专用 MySQL 关闭失败。'
  }
  $deadline = (Get-Date).AddSeconds(30)
  while ((Test-Listening) -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 1
  }
  if (Test-Listening) {
    throw "端口 $port 仍在监听。"
  }
  Write-Host "项目专用 MySQL 已停止。"
}

function Show-Status {
  if (Test-Listening) {
    Write-Host "项目专用 MySQL 运行中：127.0.0.1:$port"
    if (Test-Path $rootCnf) {
      & $mysqlAdmin "--defaults-extra-file=$rootCnf" ping 2>&1
    }
  } else {
    Write-Host "项目专用 MySQL 未运行。"
  }
}

switch ($Action) {
  'start' { Start-LocalMySQL }
  'stop' { Stop-LocalMySQL }
  'status' { Show-Status }
}
