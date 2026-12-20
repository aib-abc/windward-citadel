[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('Build','Open','Render','Package')]
    [string]$Action,
    [string]$EngineRoot = $env:UE_ROOT
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$project = Join-Path $root 'WindwardCitadel.uproject'
$level = Join-Path $root 'Content\Windward\City.umap'
$receipt = Join-Path $root 'Saved\WindwardBuild.json'
$shots = Join-Path $root 'Saved\WindwardShots'
$package = Join-Path $root 'Saved\Distribution'
if (-not $EngineRoot) {
    $key = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.6' -ErrorAction SilentlyContinue
    if ($key) { $EngineRoot = $key.InstalledDirectory }
    else { $EngineRoot = Join-Path $env:ProgramFiles 'Epic Games\UE_5.6' }
}
$engine = Join-Path $EngineRoot 'Engine'
$editor = Join-Path $engine 'Binaries\Win64\UnrealEditor.exe'
$cmd = Join-Path $engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
$uat = Join-Path $engine 'Build\BatchFiles\RunUAT.bat'
foreach ($exe in @($cmd,$editor)) {
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
        throw "UE 5.6 not found at $exe. Set -EngineRoot to your UE_5.6 directory."
    }
}
function Invoke-WindwardScript([string]$scriptName) {
    $script = Join-Path $root "Content\Python\$scriptName"
    & $cmd $project "-ExecutePythonScript=$script" -d3d12 -sm6 -unattended -nop4 -nosplash -nosound -stdout -FullStdOutLogOutput
    if ($LASTEXITCODE -ne 0) { throw "Editor error $LASTEXITCODE. See Saved\Logs." }
}
if ($Action -eq 'Build') {
    foreach ($source in @('city.glb','monuments.glb')) {
        $asset = Join-Path $root "..\web\assets\$source"
        if (-not (Test-Path -LiteralPath $asset -PathType Leaf)) { throw "Missing $source in web\assets" }
    }
    $existing = Join-Path $root 'Content\Windward'
    if ((Test-Path -LiteralPath $existing) -or (Test-Path -LiteralPath $receipt)) {
        throw 'Build output already exists. Keep that copy and build in a fresh source folder.'
    }
    Invoke-WindwardScript 'build_city.py'
    if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) { throw 'Build receipt missing. Check Saved\Logs.' }
}
if (-not (Test-Path -LiteralPath $level -PathType Leaf)) { throw 'Level not found. Run the Build action first.' }
switch ($Action) {
    'Build' { Write-Output "Editor map ready: $level" }
    'Open' { & $editor $project /Game/Windward/City -d3d12 -sm6 }
    'Render' {
        if (Test-Path -LiteralPath $shots) { throw 'Capture folder already exists. Move it before a new pass.' }
        Invoke-WindwardScript 'capture_city.py'
        if (-not (Test-Path -LiteralPath (Join-Path $shots 'capture.json'))) { throw 'Capture receipt missing. Inspect Saved\Logs.' }
        Write-Output "Camera images ready: $shots"
    }
    'Package' {
        if (Test-Path -LiteralPath $package) { throw 'Package folder already exists. Keep it and choose a fresh project copy.' }
        if (-not (Test-Path -LiteralPath $uat)) { throw "RunUAT not found at $uat" }
        & $uat BuildCookRun "-project=$project" -noP4 -installed -unattended -platform=Win64 -clientconfig=Shipping -build -cook -map=/Game/Windward/City -stage -pak -archive "-archivedirectory=$package" -utf8output
        if ($LASTEXITCODE -ne 0) { throw "RunUAT failed with code $LASTEXITCODE" }
        if (-not (Get-ChildItem -LiteralPath $package -Recurse -Filter '*.exe' -File)) { throw 'No Windows executable in the staging directory.' }
        Write-Output "Package ready: $package"
    }
}
