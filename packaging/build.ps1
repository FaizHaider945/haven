# Builds dist\HavenSetup-<version>.exe from this folder, in 5 steps:
#   1. a fresh, clean Python environment just for the build
#   2. all tests (the build stops if any test fails)
#   3. PyInstaller -> dist\Haven\Haven.exe
#   4. Inno Setup  -> dist\HavenSetup-<version>.exe
#   5. Windows Defender scan + SHA-256 fingerprint (dist\SHA256SUMS.txt)
#
# Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File D:\Pshychology\haven\haven\packaging\build.ps1
# Needs: Python 3.11+ and Inno Setup 6 (winget install JRSoftware.InnoSetup).

param([switch]$SkipTests)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Step($n, $text) { Write-Host ""; Write-Host "[$n/5] $text" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)." } }

$Version = (Select-String -Path "haven\__init__.py" -Pattern '__version__ = "([^"]+)"').Matches[0].Groups[1].Value
Write-Host "Building Haven $Version" -ForegroundColor Green

Step 1 "Creating a clean build environment (.build-venv)"
if (Test-Path ".build-venv") { Remove-Item -Recurse -Force ".build-venv" }
python -m venv .build-venv; Check "Creating the build environment"
$Py = Join-Path $Root ".build-venv\Scripts\python.exe"
& $Py -m pip install --quiet --upgrade pip; Check "Updating pip"
& $Py -m pip install --quiet -r requirements.txt "pyinstaller>=6.11"; Check "Installing packages"

Step 2 "Running the tests"
if ($SkipTests) { Write-Host "Skipped (-SkipTests)." -ForegroundColor Yellow }
else { & $Py -m unittest discover -s tests; Check "The tests (nothing was built)" }

Step 3 "Making Haven.exe with PyInstaller"
foreach ($d in "build", "dist") { if (Test-Path $d) { Remove-Item -Recurse -Force $d } }
& $Py -m PyInstaller "packaging\haven.spec" --noconfirm --clean --log-level WARN; Check "PyInstaller"
if (-not (Test-Path "dist\Haven\Haven.exe")) { throw "dist\Haven\Haven.exe was not created." }

Step 4 "Making the installer with Inno Setup"
function Find-Iscc {
    @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    ) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
$Iscc = Find-Iscc
if (-not $Iscc) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "Inno Setup 6 isn't installed. Get it free from jrsoftware.org/isdl.php, then run this again."
    }
    Write-Host "Inno Setup isn't installed yet - installing it now with winget (free, about 6 MB)..." -ForegroundColor Yellow
    winget install --id JRSoftware.InnoSetup -e --scope user --silent --accept-package-agreements --accept-source-agreements
    $Iscc = Find-Iscc
    if (-not $Iscc) {
        Write-Host "Trying a normal install (Windows may ask for permission - click Yes)..." -ForegroundColor Yellow
        winget install --id JRSoftware.InnoSetup -e --silent --accept-package-agreements --accept-source-agreements
        $Iscc = Find-Iscc
    }
    if (-not $Iscc) { throw "Couldn't install Inno Setup. Get it free from jrsoftware.org/isdl.php, then run this again." }
}
& $Iscc "/Qp" "/DAppVersion=$Version" "packaging\installer.iss"; Check "Inno Setup"
$Setup = Join-Path $Root "dist\HavenSetup-$Version.exe"

Step 5 "Virus scan and fingerprint"
$Defender = "$env:ProgramFiles\Windows Defender\MpCmdRun.exe"
if (Test-Path $Defender) {
    foreach ($target in @($Setup, (Join-Path $Root "dist\Haven"))) {
        & $Defender -Scan -ScanType 3 -File $target -DisableRemediation | Out-Null
        if ($LASTEXITCODE -eq 0) { Write-Host "Windows Defender: no threats found in $target" -ForegroundColor Green }
        else { Write-Host "Windows Defender reported something in $target (code $LASTEXITCODE). Do NOT share this file; tell Claude." -ForegroundColor Red }
    }
} else {
    Write-Host "Windows Defender command-line scanner not found; scan the file manually (right-click > Scan)." -ForegroundColor Yellow
}
$Hash = (Get-FileHash $Setup -Algorithm SHA256).Hash
"$Hash  HavenSetup-$Version.exe" | Out-File "dist\SHA256SUMS.txt" -Encoding ascii
$SizeMB = [math]::Round((Get-Item $Setup).Length / 1MB, 1)

Write-Host ""
Write-Host "Done!" -ForegroundColor Green
Write-Host "  Installer : $Setup  ($SizeMB MB)"
Write-Host "  SHA-256   : $Hash"
Write-Host "  Next      : upload it to virustotal.com, then share it together with the SHA-256 above."
