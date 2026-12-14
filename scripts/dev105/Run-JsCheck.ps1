param([string]$Script='scripts/gvnn_checks/test_time_range.mjs')
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$path=[IO.Path]::GetFullPath((Join-Path $root $Script))
if(!$path.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)-or !(Test-Path -LiteralPath $path)){
    throw 'Choose a JavaScript check inside the workspace'
}
$node=Get-Command node -ErrorAction SilentlyContinue
if($node){& $node.Source $path;exit $LASTEXITCODE}
$code=Join-Path $env:LOCALAPPDATA 'Programs\Microsoft VS Code\Code.exe'
if(!(Test-Path -LiteralPath $code)){throw 'Node or VS Code required'}
$previous=$env:ELECTRON_RUN_AS_NODE
try {
    $env:ELECTRON_RUN_AS_NODE='1'
    & $code $path
    $result=$LASTEXITCODE
} finally {
    if($null -eq $previous){Remove-Item Env:ELECTRON_RUN_AS_NODE -ErrorAction SilentlyContinue}
    else {$env:ELECTRON_RUN_AS_NODE=$previous}
}
exit $result
