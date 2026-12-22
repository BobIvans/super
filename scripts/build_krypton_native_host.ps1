$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = (Get-Command python -ErrorAction Stop).Source
$PyInstaller = & $Python -m PyInstaller --version 2>$null
if (-not $PyInstaller) {
    throw "PyInstaller is not installed. Install it in the chosen Python environment, then rerun this script."
}
$Dist = Join-Path $RepoRoot "dist\krypton-native-host"
$Work = Join-Path $env:TEMP "krypton-native-host-build"
New-Item -ItemType Directory -Force -Path $Dist | Out-Null
& $Python -m PyInstaller --noconfirm --clean --onefile --name "krypton-native-host" --paths (Join-Path $RepoRoot "src") --distpath $Dist --workpath $Work (Join-Path $PSScriptRoot "krypton_native_host_entry.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
Write-Host "Built: $(Join-Path $Dist 'krypton-native-host.exe')"
Write-Host "No host was registered and no extension was installed."
