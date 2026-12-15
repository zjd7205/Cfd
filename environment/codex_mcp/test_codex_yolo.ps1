[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:USERPROFILE ".antigravity-tools\antigravity-codex-mcp"),
    [switch]$SkipLive,
    [switch]$Mock
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$verifier = Join-Path $scriptDir "test_codex_yolo.mjs"

if (-not (Test-Path $verifier)) {
    throw "Verifier script not found: $verifier"
}

$nodeCmd = Get-Command "node" -ErrorAction SilentlyContinue
if (-not $nodeCmd) {
    throw "Node.js >= 20 is required on PATH."
}

$argsList = @($verifier, "--install-dir=$InstallDir")
if ($SkipLive) {
    $argsList += "--skip-live"
}
if ($Mock) {
    $argsList += "--mock"
}

& node @argsList
exit $LASTEXITCODE
