# CoreGuard local setup for Windows. Installs for the current user only, no system-wide changes.
# Run:  powershell -ExecutionPolicy Bypass -File setup.ps1
# The virtual environment and JDK live in %LOCALAPPDATA%\coreguard so OneDrive does not sync them.
# Uses the signed python.org build: Windows Smart App Control blocks unsigned Python builds.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$root = Join-Path $env:LOCALAPPDATA 'coreguard'
$venv = Join-Path $root 'venv'
$venvPython = Join-Path $venv 'Scripts\python.exe'
New-Item -ItemType Directory -Force $root | Out-Null

# Python 3.11 and Spark 3.5 match Microsoft Fabric Runtime 1.3.
$python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'
if (-not (Test-Path $python)) {
    Write-Host 'Downloading Python 3.11 from python.org...'
    $installer = Join-Path $root 'python-3.11.9-amd64.exe'
    Invoke-WebRequest 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile $installer
    $sig = Get-AuthenticodeSignature $installer
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
        Remove-Item $installer
        throw 'Python installer signature check failed'
    }
    $p = Start-Process $installer -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=0', 'Include_launcher=0', 'Include_test=0', 'Shortcuts=0' -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Python install failed with exit code $($p.ExitCode)" }
    Remove-Item $installer
}
if (-not (Test-Path $venvPython)) {
    & $python -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed' }
}
& $venvPython -m pip install --default-timeout=120 --retries 10 -r (Join-Path $PSScriptRoot 'requirements.txt') -e $PSScriptRoot
if ($LASTEXITCODE -ne 0) { throw 'Package install failed' }

if (-not (Get-ChildItem $root -Directory -Filter 'jdk-17*')) {
    Write-Host 'Downloading Eclipse Temurin JDK 17...'
    $api = 'https://api.adoptium.net/v3/assets/latest/17/hotspot?architecture=x64&image_type=jdk&os=windows&vendor=eclipse'
    $pkg = (Invoke-RestMethod $api)[0].binary.package
    $zip = Join-Path $root $pkg.name
    Invoke-WebRequest $pkg.link -OutFile $zip
    if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $pkg.checksum) {
        Remove-Item $zip
        throw 'JDK checksum mismatch'
    }
    Expand-Archive $zip -DestinationPath $root
    Remove-Item $zip
}

Write-Host "Setup complete. Python: $venvPython"
