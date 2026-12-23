param([string]$SdkRoot='C:\dev\tools\Reduced_CSDK_13',[switch]$Runtime)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$compiler=Join-Path $SdkRoot 'game\bin\win64\resourcecompiler.exe'
$content=Join-Path $SdkRoot 'content\citadel_addons\invoker_rem'
$game=Join-Path $SdkRoot 'game\citadel'
if (-not (Test-Path -LiteralPath $compiler)) { throw "Compiler missing: $compiler" }
New-Item -ItemType Directory -Force -Path $content | Out-Null
& python (Join-Path $PSScriptRoot 'prepare_materials.py')
if ($LASTEXITCODE -ne 0) { throw 'Material source preparation failed' }
if ($Runtime) {
    & python (Join-Path $PSScriptRoot 'prepare_icons.py')
    if ($LASTEXITCODE -ne 0) { throw 'Icon preparation failed' }
    & python (Join-Path $PSScriptRoot 'prepare_runtime_skeleton.py')
    if ($LASTEXITCODE -ne 0) { throw 'Runtime skeleton source preparation failed' }
    & python (Join-Path $PSScriptRoot 'prepare_runtime_clips.py')
    if ($LASTEXITCODE -ne 0) { throw 'Runtime clip source preparation failed' }
    & python (Join-Path $PSScriptRoot 'prepare_runtime_graphs.py')
    if ($LASTEXITCODE -ne 0) { throw 'Runtime graph recovery failed' }
    & python (Join-Path $PSScriptRoot 'wire_runtime_graphs.py')
    if ($LASTEXITCODE -ne 0) { throw 'Runtime graph wiring failed' }
    & python (Join-Path $PSScriptRoot 'prepare_modeldoc.py') --runtime
    if (Test-Path -LiteralPath (Join-Path $projectRoot 'config\runtime_helper.json')) { & python (Join-Path $PSScriptRoot 'prepare_helper_models.py') }
} else {
    & python (Join-Path $PSScriptRoot 'prepare_modeldoc.py')
}
if ($LASTEXITCODE -ne 0) { throw 'ModelDoc source preparation failed' }
Copy-Item -Path (Join-Path $projectRoot 'staging\content\*') -Destination $content -Recurse -Force
$materialLog=Join-Path $projectRoot 'reports\csdk13_material_compile.log'
& $compiler -i (Join-Path $content 'models\invoker_rem\*.vmat') -game $game -nop4 *> $materialLog
# This compiler returns success even when resource compilation fails. Check
# its diagnostic summary as well as the process exit code.
if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $materialLog -Pattern 'RESOURCE COMPILE ERROR:|ERROR: .*failed' -Quiet)) { throw "Material compile failed: $materialLog" }
$modelLog=Join-Path $projectRoot 'reports\csdk13_model_compile.log'
if ($Runtime) {
    foreach ($step in @(@('icons','panorama\image_compiler.vdata'),@('skeleton','models\heroes_wip\familiar\familiar.vnmskel'),@('clips','models\invoker_rem\clips\*.vnmclip'),@('graphs','animgraphs\invoker_rem\*.vnmgraph'))) {
        $stepLog=Join-Path $projectRoot ('reports\runtime_'+$step[0]+'_compile.log')
        & $compiler -i (Join-Path $content $step[1]) -game $game -nop4 *> $stepLog
        if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $stepLog -Pattern 'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation|loses value information' -Quiet)) { throw "Runtime $($step[0]) compile failed: $stepLog" }
    }
    $modelLog=Join-Path $projectRoot 'reports\runtime_model_compile.log'
}
& $compiler -i (Join-Path $content 'models\heroes_wip\familiar\familiar_wip.vmdl') -game $game -nop4 -fshallow *> $modelLog
if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $modelLog -Pattern 'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation' -Quiet)) { throw "Model compile failed: $modelLog" }
Write-Output (Join-Path $SdkRoot 'game\citadel_addons\invoker_rem\models\heroes_wip\familiar\familiar_wip.vmdl_c')
if ($Runtime -and (Test-Path -LiteralPath (Join-Path $projectRoot 'config\runtime_helper.json'))) {
    foreach ($helper in (Get-Content -LiteralPath (Join-Path $projectRoot 'config\runtime_helper.json') -Raw | ConvertFrom-Json)) {
        $helperLog=Join-Path $projectRoot ('reports\runtime_helper_'+$helper.variant+'_compile.log')
        & $compiler -i (Join-Path $content $helper.source) -game $game -nop4 -fshallow *> $helperLog
        if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $helperLog -Pattern 'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation' -Quiet)) { throw "Helper compile failed: $helperLog" }
    }
}
