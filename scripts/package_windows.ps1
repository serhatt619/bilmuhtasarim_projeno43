param(
    [string] $Python = "python",
    [string] $Destination = "build/windows-portable",
    [string] $Intermediate = "build/windows-pyinstaller"
)

$ErrorActionPreference = "Stop"
$Python = (Get-Command $Python -CommandType Application).Source
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $icon = (Resolve-Path 'src/assets/icon.ico').Path
    $assets = (Resolve-Path 'src/assets').Path
    $schema = (Resolve-Path 'src/app/database/schema.sql').Path
    $migrations = (Resolve-Path 'src/app/database/migrations').Path
    & $Python -m PyInstaller --noconfirm --windowed --name Okiyici --icon $icon `
        --add-data "$assets;assets" --add-data "$schema;app/database" `
        --add-data "$migrations;app/database/migrations" --collect-all flet_desktop `
        --paths src --distpath $Destination --workpath $Intermediate --specpath $Intermediate src/main.py
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}

