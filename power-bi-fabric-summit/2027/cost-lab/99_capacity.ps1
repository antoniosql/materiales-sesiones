<#
.SYNOPSIS
  Pausa, reanuda o consulta una capacidad del lab.

.EXAMPLE
  .\99_capacity.ps1 -Action status  -Role prod
  .\99_capacity.ps1 -Action suspend -Role prod
  .\99_capacity.ps1 -Action resume  -Role prod

.NOTES
  Al pausar, el uso suavizado pendiente se factura de golpe (se ve en Cost Management al día siguiente).
  Para la "pausa nocturna" de la semana después (D-7 → D-0), programa este script con el Programador de
  tareas de Windows o con Azure Automation. Los comandos de ejemplo están en el README; este script no
  crea tareas programadas por sí solo.
#>
param(
  [Parameter(Mandatory)][ValidateSet('status', 'suspend', 'resume')][string]$Action,
  [ValidateSet('prod', 'monitor')][string]$Role = 'prod',
  [string]$ConfigPath = (Join-Path $PSScriptRoot 'config.json')
)
$ErrorActionPreference = 'Stop'
$cfg = Get-Content $ConfigPath -Raw | ConvertFrom-Json
$name = $cfg.capacities.$Role.name
$base = "https://management.azure.com/subscriptions/$($cfg.azure.subscription_id)/resourceGroups/$($cfg.azure.resource_group)/providers/Microsoft.Fabric/capacities/$name"
$api = 'api-version=2023-11-01'

switch ($Action) {
  'status'  { az rest --method get  --url "$base`?$api" --query "{name:name, sku:sku.name, state:properties.state}" -o table }
  'suspend' { az rest --method post --url "$base/suspend?$api"; Write-Host "${name}: suspensión solicitada" }
  'resume'  { az rest --method post --url "$base/resume?$api";  Write-Host "${name}: reanudación solicitada" }
}
if ($LASTEXITCODE -ne 0) { throw "La operación $Action sobre $name ha fallado" }
