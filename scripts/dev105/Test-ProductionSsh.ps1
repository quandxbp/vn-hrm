$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'SRV105-QLDA'){throw 'Run this check from .105'}
$remote=@'
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'WIN-I5S839ADRT0'){throw 'Unexpected production host'}
Write-Output ('HOST='+$env:COMPUTERNAME)
Write-Output ('USER='+[Security.Principal.WindowsIdentity]::GetCurrent().Name)
Write-Output ('HEAD='+(& git -C C:\KimAcademy\source rev-parse HEAD))
& docker compose -p kimacademy128 -f C:\KimAcademy\compose.production.yml --profile zalo ps
if($LASTEXITCODE -ne 0){throw 'Cannot read production Docker state'}
Write-Output ('HTTPS='+[int](Invoke-WebRequest https://kimacademy.uk/web/login -UseBasicParsing -TimeoutSec 20).StatusCode)
'@
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($remote))
& ssh kimacademy-production powershell -NoProfile -EncodedCommand $encoded
if($LASTEXITCODE -ne 0){throw 'Production SSH check failed'}
