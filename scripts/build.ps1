param(
    [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe',
    [switch]$IncludeDragon,
    [switch]$IncludeOrbs,
    [switch]$IncludeFaces
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath $Blender)) { throw "Blender not found: $Blender" }
$env:BLENDER_USER_CONFIG = Join-Path $projectRoot 'tools\blender-profile\config'
$env:BLENDER_USER_SCRIPTS = Join-Path $projectRoot 'tools\blender-profile\scripts'
$env:BLENDER_USER_EXTENSIONS = Join-Path $projectRoot 'tools\blender-profile\extensions'
$logPath = Join-Path $projectRoot 'reports\rig_build.log'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $logPath) | Out-Null
& $Blender --factory-startup --background --python-exit-code 1 --python (Join-Path $PSScriptRoot 'build_invoker_rem.py') *> $logPath
if ($LASTEXITCODE -ne 0) { throw "Rig build failed. See $logPath" }
Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_on_rem.blend')
Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_on_rem.glb')
if ($IncludeDragon -or $IncludeOrbs -or $IncludeFaces) {
    $dragonLog = Join-Path $projectRoot 'reports\animation_dragon_build.log'
    & $Blender --factory-startup --background (Join-Path $projectRoot 'assets\rigged\invoker_on_rem.blend') --python-exit-code 1 --python (Join-Path $PSScriptRoot 'add_animation_and_dragon.py') *> $dragonLog
    if ($LASTEXITCODE -ne 0) { throw "Animation/dragon build failed. See $dragonLog" }
    Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_rem_dragon.blend')
    Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_rem_dragon_animated.glb')
}
if ($IncludeOrbs -or $IncludeFaces) {
    $idleLog = Join-Path $projectRoot 'reports\idle_orbs_neck_build.log'
    & $Blender --factory-startup --background (Join-Path $projectRoot 'assets\rigged\invoker_rem_dragon.blend') --python-exit-code 1 --python (Join-Path $PSScriptRoot 'add_idle_orbs_neck.py') *> $idleLog
    if ($LASTEXITCODE -ne 0) { throw "Idle/orb build failed. See $idleLog" }
    Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_rem_orbs.blend')
    Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_rem_orbs_idle.glb')
}
if ($IncludeFaces) {
    $faceLog = Join-Path $projectRoot 'reports\facial_build.log'
    & $Blender --factory-startup --background (Join-Path $projectRoot 'assets\rigged\invoker_rem_orbs.blend') --python-exit-code 1 --python (Join-Path $PSScriptRoot 'add_facial_expressions.py') *> $faceLog
    if ($LASTEXITCODE -ne 0) { throw "Facial build failed. See $faceLog" }
    Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_rem_faces.blend')
    Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_idle_faces.glb')
    Write-Output (Join-Path $projectRoot 'assets\rigged\invoker_facial_action_demo.glb')
}
