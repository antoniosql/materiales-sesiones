<#
.SYNOPSIS
  Borra el grupo de recursos del lab (capacidades y presupuesto). Destructivo: pide escribir el nombre del grupo.
  Ejecuta antes 06_teardown.py --yes para borrar los workspaces de Fabric.
#>
param([string]$ConfigPath = (Join-Path $PSScriptRoot 'config.json'))
$ErrorActionPreference = 'Stop'
$cfg = Get-Content $ConfigPath -Raw | ConvertFrom-Json
$rg = $cfg.azure.resource_group
az account set --subscription $cfg.azure.subscription_id
Write-Host "Se borrará el grupo de recursos '$rg' con las capacidades $($cfg.capacities.prod.name) y $($cfg.capacities.monitor.name)."
$typed = Read-Host "Escribe el nombre del grupo para confirmar"
if ($typed -ne $rg) { Write-Host 'No coincide. No se borra nada.'; exit 1 }
az group delete --name $rg --yes --no-wait
Write-Host "Borrado de $rg solicitado. El presupuesto vive en el grupo y se elimina con él."
