param(
  [string]$Python = "python"
)

$ErrorActionPreference = "Stop"

Write-Host "== compileall =="
& $Python -m compileall -q .

Write-Host "== pytest =="
& $Python -m pytest -q

Write-Host "CI OK"

