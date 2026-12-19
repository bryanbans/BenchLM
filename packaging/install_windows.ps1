# Per-user Windows installer (no admin rights required):
# - Installs Vulcaris.exe (Desktop App) to %LOCALAPPDATA%\Vulcaris\Vulcaris.exe
# - Installs vulcaris.exe (Terminal CLI) to %LOCALAPPDATA%\Vulcaris\bin\vulcaris.exe and adds to user PATH
# - Creates Start Menu shortcut for Vulcaris
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root "dist"
$GuiSrc = Join-Path $Dist "Vulcaris.exe"
$CliSrc = Join-Path $Dist "vulcaris-cli.exe"

if (-not (Test-Path $GuiSrc) -or -not (Test-Path $CliSrc)) {
    throw "Executables not found in $Dist. Run packaging\build_exe.ps1 first."
}

$InstallRoot = Join-Path $env:LOCALAPPDATA "Vulcaris"
$CliDir = Join-Path $InstallRoot "bin"
New-Item -ItemType Directory -Force -Path $InstallRoot, $CliDir | Out-Null

Copy-Item -Force $GuiSrc (Join-Path $InstallRoot "Vulcaris.exe")
Copy-Item -Force $CliSrc (Join-Path $CliDir "vulcaris.exe")

# Add %LOCALAPPDATA%\Vulcaris\bin to user PATH (idempotent)
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $UserPath) { $UserPath = "" }
$Parts = $UserPath -split ";" | Where-Object { $_ -ne "" }
if ($Parts -notcontains $CliDir) {
    $NewPath = (($Parts + $CliDir) -join ";")
    [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
    Write-Output "Added $CliDir to user PATH (open a new terminal to run `vulcaris`)."
}

# Create Start Menu shortcut
$StartMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Vulcaris.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($StartMenu)
$Shortcut.TargetPath = Join-Path $InstallRoot "Vulcaris.exe"
$Shortcut.WorkingDirectory = $InstallRoot
$Shortcut.Description = "Vulcaris — Local AI Workbench"
$Shortcut.Save()

Write-Output "Installed Vulcaris Desktop App: $InstallRoot\Vulcaris.exe"
Write-Output "Installed Vulcaris Terminal CLI: $CliDir\vulcaris.exe"
Write-Output "Created Start Menu shortcut: $StartMenu"
