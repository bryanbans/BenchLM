# Per-user Windows installer (no admin rights required):
# - Installs BenchLM.exe (Desktop App) to %LOCALAPPDATA%\BenchLM\BenchLM.exe
# - Installs benchlm.exe (Terminal CLI) to %LOCALAPPDATA%\BenchLM\bin\benchlm.exe and adds to user PATH
# - Creates Start Menu shortcut for BenchLM
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root "dist"
$GuiSrc = Join-Path $Dist "BenchLM.exe"
$CliSrc = Join-Path $Dist "benchlm-cli.exe"

if (-not (Test-Path $GuiSrc) -or -not (Test-Path $CliSrc)) {
    throw "Executables not found in $Dist. Run packaging\build_exe.ps1 first."
}

$InstallRoot = Join-Path $env:LOCALAPPDATA "BenchLM"
$CliDir = Join-Path $InstallRoot "bin"
New-Item -ItemType Directory -Force -Path $InstallRoot, $CliDir | Out-Null

Copy-Item -Force $GuiSrc (Join-Path $InstallRoot "BenchLM.exe")
Copy-Item -Force $CliSrc (Join-Path $CliDir "benchlm.exe")

# Add %LOCALAPPDATA%\BenchLM\bin to user PATH (idempotent)
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $UserPath) { $UserPath = "" }
$Parts = $UserPath -split ";" | Where-Object { $_ -ne "" }
if ($Parts -notcontains $CliDir) {
    $NewPath = (($Parts + $CliDir) -join ";")
    [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
    Write-Output "Added $CliDir to user PATH (open a new terminal to run `benchlm`)."
}

# Create Start Menu shortcut
$StartMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\BenchLM.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($StartMenu)
$Shortcut.TargetPath = Join-Path $InstallRoot "BenchLM.exe"
$Shortcut.WorkingDirectory = $InstallRoot
$Shortcut.Description = "BenchLM — Local AI Workbench"
$Shortcut.Save()

Write-Output "Installed BenchLM Desktop App: $InstallRoot\BenchLM.exe"
Write-Output "Installed BenchLM Terminal CLI: $CliDir\benchlm.exe"
Write-Output "Created Start Menu shortcut: $StartMenu"
