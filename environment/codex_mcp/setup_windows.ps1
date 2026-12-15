[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:USERPROFILE ".antigravity-tools\antigravity-codex-mcp"),
    [ValidateSet("danger-full-access", "workspace-write", "read-only")]
    [string]$Sandbox = "danger-full-access",
    [ValidateSet("never", "on-request", "inherit")]
    [string]$ApprovalPolicy = "never",
    [string]$RepoUrl = "https://github.com/2479767779/antigravity-codex-mcp.git",
    [switch]$SkipPlugin,
    [switch]$SkipTest,
    [switch]$Uninstall
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Assert-Command {
    param(
        [string]$Name,
        [string]$Hint
    )
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $cmd) {
        throw "Required command '$Name' was not found on PATH. $Hint"
    }
    return $cmd
}

function Invoke-Checked {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [string]$WorkingDirectory = ""
    )
    if ($WorkingDirectory) {
        Push-Location $WorkingDirectory
    }
    try {
        & $FilePath @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
        }
    } finally {
        if ($WorkingDirectory) {
            Pop-Location
        }
    }
}

Write-Step "Checking prerequisites (Git, Node.js >= 20, npm)"
$null = Assert-Command -Name "git" -Hint "Install Git for Windows first."
$nodeCmd = Assert-Command -Name "node" -Hint "Install Node.js 20+ (LTS) first."
$null = Assert-Command -Name "npm" -Hint "Ensure npm is installed with Node.js."

$nodeVersionRaw = (& node --version).Trim()
Write-Host "Node.js: $nodeVersionRaw ($($nodeCmd.Source))"
$nodeMajor = [int]($nodeVersionRaw.TrimStart("v").Split(".")[0])
if ($nodeMajor -lt 20) {
    throw "Node.js >= 20 is required by antigravity-codex-mcp, found $nodeVersionRaw."
}

$codexCmd = Get-Command "codex" -ErrorAction SilentlyContinue
if ($codexCmd) {
    $codexVersion = (& codex --version 2>&1 | Out-String).Trim()
    Write-Host "Codex CLI: $codexVersion ($($codexCmd.Source))"
} else {
    Write-Warning "Codex CLI ('codex') was not found on PATH. Install with: npm i -g @openai/codex && codex login"
}

if ($Uninstall) {
    Write-Step "Uninstalling antigravity-codex-mcp from Antigravity"
    $installScript = Join-Path $InstallDir "scripts\install.mjs"
    if (-not (Test-Path $installScript)) {
        throw "Install script not found at '$installScript'. Nothing to uninstall."
    }
    Invoke-Checked -FilePath "node" -Arguments @($installScript, "--uninstall") -WorkingDirectory $InstallDir
    Write-Host "Uninstall complete." -ForegroundColor Green
    exit 0
}

Write-Step "Cloning or updating 2479767779/antigravity-codex-mcp"
$parentDir = Split-Path -Parent $InstallDir
if ($parentDir -and -not (Test-Path $parentDir)) {
    New-Item -ItemType Directory -Path $parentDir -Force | Out-Null
}

if (Test-Path (Join-Path $InstallDir ".git")) {
    Write-Host "Repository exists at $InstallDir; fetching latest main..."
    Invoke-Checked -FilePath "git" -Arguments @("fetch", "origin", "main") -WorkingDirectory $InstallDir
    Invoke-Checked -FilePath "git" -Arguments @("checkout", "main") -WorkingDirectory $InstallDir
    Invoke-Checked -FilePath "git" -Arguments @("pull", "--ff-only", "origin", "main") -WorkingDirectory $InstallDir
} elseif (Test-Path $InstallDir) {
    throw "Target directory '$InstallDir' already exists and is not a Git repository. Pass a different -InstallDir or clean it first."
} else {
    Invoke-Checked -FilePath "git" -Arguments @("clone", $RepoUrl, $InstallDir)
}

Write-Step "Installing npm dependencies (with npmmirror lockfile guard)"
$activeRegistry = (& npm config get registry).Trim()
Write-Host "Active npm registry: $activeRegistry"
$lockFile = Join-Path $InstallDir "package-lock.json"
$skipLock = $false
if (Test-Path $lockFile) {
    $lockSample = Get-Content -Path $lockFile -Raw
    if (($lockSample -match "registry\.npmmirror\.com") -and ($activeRegistry -notmatch "npmmirror\.com")) {
        Write-Warning "Detected npmmirror URLs in package-lock.json while active registry is '$activeRegistry'."
        Write-Host "Temporarily bypassing mismatched package-lock.json to avoid npm EALLOWREMOTE error..."
        Remove-Item -Path $lockFile -Force
        $skipLock = $true
    }
}

if ($skipLock) {
    Invoke-Checked -FilePath "npm" -Arguments @("install", "--no-package-lock") -WorkingDirectory $InstallDir
} else {
    Invoke-Checked -FilePath "npm" -Arguments @("install") -WorkingDirectory $InstallDir
}

Write-Step "Building Codex Console single-file UI"
Invoke-Checked -FilePath "npm" -Arguments @("run", "build:ui") -WorkingDirectory $InstallDir
$consoleHtml = Join-Path $InstallDir "dist\console.html"
if (-not (Test-Path $consoleHtml)) {
    throw "Expected UI bundle not found: $consoleHtml"
}
Write-Host "UI bundle built: $consoleHtml"

Write-Step "Registering MCP server and codex-autopilot plugin into Antigravity App"
$installArgs = @(
    "scripts/install.mjs",
    "--sandbox=$Sandbox",
    "--approval=$ApprovalPolicy",
    "--skip-build"
)
if ($SkipPlugin) {
    $installArgs += "--skip-plugin"
}
Invoke-Checked -FilePath "node" -Arguments $installArgs -WorkingDirectory $InstallDir

$configDir = if ($env:ANTIGRAVITY_CONFIG_DIR) { $env:ANTIGRAVITY_CONFIG_DIR } else { Join-Path $env:USERPROFILE ".gemini\config" }
$mcpConfigPath = Join-Path $configDir "mcp_config.json"
$pluginJsonPath = Join-Path $configDir "plugins\codex-autopilot\plugin.json"

if (-not (Test-Path $mcpConfigPath)) {
    throw "Expected MCP config not found after install: $mcpConfigPath"
}
$mcpJson = Get-Content -Path $mcpConfigPath -Raw | ConvertFrom-Json
if (-not $mcpJson.mcpServers.codex) {
    throw "mcpServers.codex entry missing in $mcpConfigPath"
}
Write-Host "Verified MCP config: $mcpConfigPath"
Write-Host "  command: $($mcpJson.mcpServers.codex.command)"
Write-Host "  args:    $($mcpJson.mcpServers.codex.args -join ' ')"
Write-Host "  sandbox: $($mcpJson.mcpServers.codex.env.CODEX_MCP_DEFAULT_SANDBOX)"
Write-Host "  approval:$($mcpJson.mcpServers.codex.env.CODEX_MCP_APPROVAL_POLICY)"

if (-not $SkipPlugin) {
    if (-not (Test-Path $pluginJsonPath)) {
        throw "Expected codex-autopilot plugin manifest not found: $pluginJsonPath"
    }
    Write-Host "Verified plugin: $pluginJsonPath"
}

if (-not $SkipTest) {
    Write-Step "Running antigravity-codex-mcp unit tests"
    Invoke-Checked -FilePath "npm" -Arguments @("test") -WorkingDirectory $InstallDir
}

Write-Step "Checking Codex CLI login status"
if ($codexCmd) {
    $loginOut = (& codex login status 2>&1 | Out-String).Trim()
    Write-Host "codex login status: $loginOut"
    if ($LASTEXITCODE -ne 0 -or $loginOut -match "Not logged in") {
        Write-Warning "Codex CLI is not logged in yet. Run 'codex login' to sign in with your ChatGPT account."
    }
}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "Next steps in Antigravity App (Windows):"
Write-Host "  1. Open Additional Options (...) > MCP Servers and refresh/reload 'codex'."
Write-Host "  2. Open 'Codex Console' from the right side pane '+' menu or left sidebar."
Write-Host "  3. Turn ON Auto-Delegate (recommended: Whitelist mode with your project folder)."
Write-Host "  4. Run .\environment\codex_mcp\test_codex_yolo.ps1 to verify 'codex --yolo' and MCP execution."
