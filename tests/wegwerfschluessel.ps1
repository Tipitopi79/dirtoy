# Legt fuer Tests einen Wegwerf-Schluessel an (neu) oder signiert damit eine Datei. Nie der echte Signierschluessel.
param([string]$Akt, [string]$Pfx, [string]$Datei)
$ErrorActionPreference = 'Stop'
. (Join-Path (Split-Path $PSScriptRoot) 'src\core\15-signatur.ps1')
. (Join-Path (Split-Path $PSScriptRoot) 'tools\signierung.ps1')
$pass = ConvertTo-SecureString 'wegwerf-passphrase-test' -AsPlainText -Force
if ($Akt -eq 'neu') { New-SigningKey $Pfx $pass } else { New-UpdateSignature ([IO.File]::ReadAllBytes($Datei)) $Pfx $pass }
