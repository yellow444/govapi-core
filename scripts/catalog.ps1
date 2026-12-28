param(
    [Parameter(Mandatory)]
    [ValidateSet('start', 'mcp', 'check', 'stop')]
    [string]$Action
)

$ErrorActionPreference = 'Stop'
# Minimal MCP environments can omit the Windows paths Docker uses to find Compose.
if (!$env:ProgramFiles) { $env:ProgramFiles = [Environment]::GetFolderPath('ProgramFiles') }
if (!$env:ProgramData) { $env:ProgramData = [Environment]::GetFolderPath('CommonApplicationData') }
Set-Location -LiteralPath (Join-Path $PSScriptRoot '..')
switch ($Action) {
    start { docker compose up --build --wait --wait-timeout 60 }
    mcp   { docker compose exec -T core govapi-mcp --core-port 8765 }
    check { docker compose exec -T core python scripts/check_catalog.py }
    stop  { docker compose down }
}
exit $LASTEXITCODE
