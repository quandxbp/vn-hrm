param(
    [ValidateSet('Start','Stop','Status','Upgrade')][string]$Action='Status',
    [string]$Modules='edu_gvnn'
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
if($env:COMPUTERNAME -ne 'SRV105-QLDA' -or $root -ne 'C:\inetpub\wwwroot\vn-hrm'){
    throw 'This helper is only for the development checkout on .105'
}
Set-Location -LiteralPath $root
if(!(Test-Path '.env.dev105') -or !(Test-Path 'config.dev105\odoo.conf')){
    throw 'Development runtime configuration missing; read docs/DEV_SERVER_105.md'
}
$compose=@('compose','-p','kimacademydev105','-f','compose.dev105.yml')
function CheckedDocker([string[]]$Arguments){
    $previousPreference=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        & docker @compose @Arguments
        $exitCode=$LASTEXITCODE
    } finally {$ErrorActionPreference=$previousPreference}
    if($exitCode -ne 0){throw "Development Docker command failed: $exitCode"}
}
if($Action -eq 'Status'){CheckedDocker @('ps');exit}
if($Action -eq 'Stop'){CheckedDocker @('stop','preview','web','db');exit}
CheckedDocker @('up','-d','db')
$ready=$false
for($i=0;$i -lt 30;$i++){
    & docker @compose exec -T db pg_isready -U odoo -d kimacademy 2>$null | Out-Null
    if($LASTEXITCODE -eq 0){$ready=$true;break}
    Start-Sleep -Seconds 2
}
if(!$ready){throw 'Development PostgreSQL not ready'}
if($Action -eq 'Upgrade'){
    if($Modules -notmatch '^[a-z][a-z0-9_]*(,[a-z][a-z0-9_]*)*$'){throw 'Invalid addon names'}
    CheckedDocker @('stop','preview','web')
    $stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
    $backup=Join-Path $root 'artifacts\dev105-backups'
    New-Item -ItemType Directory -Path $backup -Force|Out-Null
    CheckedDocker @('exec','-T','db','pg_dump','-U','odoo','-Fc','-f',"/tmp/before-$stamp.dump",'kimacademy')
    CheckedDocker @('cp',"db:/tmp/before-$stamp.dump",(Join-Path $backup "before-$stamp.dump"))
    CheckedDocker @('run','--rm','--no-deps','-T','web','odoo','-d','kimacademy','-u',$Modules,
        '--stop-after-init','--no-http','--max-cron-threads=0')
    Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'neutralize.sql') |
        & docker @compose exec -T db psql -U odoo -d kimacademy
    if($LASTEXITCODE -ne 0){throw 'Neutralization failed; web remains stopped'}
}
$sql="SELECT CASE WHEN (SELECT value FROM ir_config_parameter WHERE key='database.is_neutralized') IN ('True','true','1') AND NOT EXISTS(SELECT 1 FROM ir_cron WHERE active) AND NOT EXISTS(SELECT 1 FROM edu_video_config WHERE processing_enabled OR review_enabled OR auto_upload OR review_auto OR client_secret IS NOT NULL OR refresh_token IS NOT NULL OR youtube_refresh_token IS NOT NULL OR review_api_key IS NOT NULL) AND NOT EXISTS(SELECT 1 FROM edu_zalo_config WHERE auto_send) THEN 'safe' ELSE 'unsafe' END"
$safe=& docker @compose exec -T db psql -U odoo -d kimacademy -At -c $sql
if($LASTEXITCODE -ne 0 -or ($safe|Out-String).Trim() -ne 'safe'){
    throw 'Development DB is missing or not neutralized; web was not started'
}
CheckedDocker @('up','-d','web','preview')
Write-Output 'Development Odoo: http://localhost:8069 (cron disabled; integrations disabled)'
