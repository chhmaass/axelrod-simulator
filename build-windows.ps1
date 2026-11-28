$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    py -3 -m venv .venv
    if ($LASTEXITCODE) { throw 'Could not create the build environment.' }
    $Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    & $Python -m pip install '.[bundle]'
    if ($LASTEXITCODE) { throw 'Could not install the app and packaging dependencies.' }
    & $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name AxelrodSimulator src/axelrod_simulator/__main__.py
    if ($LASTEXITCODE) { throw 'Windows application build failed.' }
    Copy-Item THIRD_PARTY_LICENSE.txt dist/AxelrodSimulator/
    Compress-Archive -Path dist/AxelrodSimulator -DestinationPath dist/AxelrodSimulator-Windows.zip -Force
}
finally {
    Pop-Location
}
