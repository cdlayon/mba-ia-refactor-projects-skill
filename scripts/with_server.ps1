<#
.SYNOPSIS  Sobe um projeto, espera a porta abrir, roda o smoke test e derruba o servidor.
.EXAMPLE   ./scripts/with_server.ps1 -Project code-smells-project -Server "python app.py" -Smoke smoke_project1.py -Port 5000 -Env @{ADMIN_TOKEN='test-token'}
#>
param(
  [Parameter(Mandatory)] [string]$Project,
  [Parameter(Mandatory)] [string]$Server,
  [Parameter(Mandatory)] [string]$Smoke,
  [int]$Port = 5000,
  [hashtable]$Env = @{}
)
$root = Split-Path -Parent $PSScriptRoot
$dir = Join-Path $root $Project
foreach ($k in $Env.Keys) { Set-Item -Path "Env:$k" -Value $Env[$k] }
$log = Join-Path $env:TEMP "server-$Project.log"
$parts = $Server -split ' ', 2
$proc = Start-Process -FilePath (Get-Command $parts[0]).Source -ArgumentList $parts[1] -WorkingDirectory $dir `
        -RedirectStandardOutput $log -RedirectStandardError "$log.err" -PassThru -WindowStyle Hidden
$code = 1
try {
  $up = $false
  1..40 | ForEach-Object {
    if (-not $up) {
      try { $c = New-Object Net.Sockets.TcpClient('127.0.0.1', $Port); $c.Close(); $up = $true } catch { Start-Sleep -Milliseconds 500 }
    }
  }
  if (-not $up) { Write-Host "SERVIDOR NAO SUBIU"; Get-Content $log, "$log.err"; $code = 2 }
  else {
    Write-Host "Servidor no ar (pid $($proc.Id)) - porta $Port"
    python (Join-Path $PSScriptRoot $Smoke) "http://127.0.0.1:$Port" | Out-Host
    $code = $LASTEXITCODE
  }
} finally {
  if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force }
  Get-CimInstance Win32_Process -Filter "ParentProcessId=$($proc.Id)" -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
exit $code
