<#
.SYNOPSIS
  D-24 · Crea la infraestructura de Azure del FraSoHome Cost Lab: grupo de recursos, capacidades F4 y F2,
  presupuesto con alertas y (opcional) los usuarios de prueba.

.EXAMPLE
  .\00_provision.ps1                      # capacidades + presupuesto
  .\00_provision.ps1 -CreateTestUsers     # además crea laura/marta/ivan/consultor en Entra ID

.NOTES
  Requiere Azure CLI con sesión iniciada (az login) en el tenant de FraSoHome y permisos de Contributor
  en la suscripción. -CreateTestUsers requiere además User Administrator en Entra ID.
  Las capacidades quedan ACTIVAS al crearse: empiezan a facturar desde ese momento.
#>
param(
  [string]$ConfigPath = (Join-Path $PSScriptRoot 'config.json'),
  [switch]$CreateTestUsers
)
$ErrorActionPreference = 'Stop'

$cfg = Get-Content $ConfigPath -Raw | ConvertFrom-Json
$sub = $cfg.azure.subscription_id
$rg  = $cfg.azure.resource_group
$loc = $cfg.azure.location
$api = '2023-11-01'

function Invoke-AzRestPut([string]$url, $bodyObject) {
  $tmp = New-TemporaryFile
  try {
    $bodyObject | ConvertTo-Json -Depth 10 | Set-Content -Path $tmp -Encoding utf8
    az rest --method put --url $url --body "@$tmp" --headers "Content-Type=application/json" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "az rest PUT falló: $url" }
  } finally { Remove-Item $tmp -ErrorAction SilentlyContinue }
}

Write-Host "== Suscripción $sub"
az account set --subscription $sub
if ($LASTEXITCODE -ne 0) { throw 'No puedo seleccionar la suscripción. ¿Has hecho az login?' }

Write-Host "== Grupo de recursos $rg ($loc)"
$tagArgs = @()
$cfg.azure.tags.PSObject.Properties | ForEach-Object { $tagArgs += "$($_.Name)=$($_.Value)" }
az group create --name $rg --location $loc --tags @tagArgs | Out-Null

Write-Host "== Proveedor Microsoft.Fabric"
az provider register --namespace Microsoft.Fabric | Out-Null

$tags = @{}
$cfg.azure.tags.PSObject.Properties | ForEach-Object { $tags[$_.Name] = $_.Value }

foreach ($role in @('prod', 'monitor')) {
  $cap = $cfg.capacities.$role
  $url = "https://management.azure.com/subscriptions/$sub/resourceGroups/$rg/providers/Microsoft.Fabric/capacities/$($cap.name)?api-version=$api"
  Write-Host "== Capacidad $($cap.name) ($($cap.sku))"
  Invoke-AzRestPut $url @{
    location   = $loc
    sku        = @{ name = $cap.sku; tier = 'Fabric' }
    properties = @{ administration = @{ members = @($cfg.azure.capacity_admins) } }
    tags       = $tags + @{ 'lab-role' = $role }
  }
}

Write-Host "== Presupuesto $($cfg.azure.budget.name)"
$b = $cfg.azure.budget
$notifications = @{}
foreach ($pct in 50, 80, 100) {
  $notifications["Actual_$pct"] = @{
    enabled       = $true
    operator      = 'GreaterThan'
    threshold     = $pct
    thresholdType = 'Actual'
    contactEmails = @($b.alert_emails)
  }
}
$notifications['Forecasted_100'] = @{
  enabled = $true; operator = 'GreaterThan'; threshold = 100; thresholdType = 'Forecasted'; contactEmails = @($b.alert_emails)
}
Invoke-AzRestPut "https://management.azure.com/subscriptions/$sub/resourceGroups/$rg/providers/Microsoft.Consumption/budgets/$($b.name)?api-version=2023-05-01" @{
  properties = @{
    category      = 'Cost'
    amount        = $b.amount_usd
    timeGrain     = 'Monthly'
    timePeriod    = @{ startDate = "$($b.start_date)T00:00:00Z"; endDate = "$($b.end_date)T00:00:00Z" }
    notifications = $notifications
  }
}

if ($CreateTestUsers) {
  Write-Host "== Usuarios de prueba (las contraseñas se muestran UNA vez: guárdalas en tu gestor de contraseñas)"
  foreach ($p in $cfg.users.PSObject.Properties) {
    $upn = $p.Value
    $exists = az ad user show --id $upn --query id -o tsv 2>$null
    if ($exists) { Write-Host "   $upn ya existe"; continue }
    # Sin caracteres que az.cmd pueda interpretar (%, !, &, ^); se garantiza mayúscula, minúscula, dígito y símbolo
    $initialPassword = (-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 16 | ForEach-Object { [char]$_ })) + 'Fs9-'
    az ad user create --display-name "Lab $($p.Name)" --user-principal-name $upn --password $initialPassword --force-change-password-next-sign-in false | Out-Null
    Write-Host "   $upn  ->  $initialPassword"
  }
  Write-Host "   Recuerda: asigna licencia Fabric (Free) / Power BI Pro si hace falta y excluye estas cuentas de MFA SOLO en el tenant demo."
}

Write-Host ''
Write-Host 'Hecho. Siguientes pasos:'
Write-Host '  1. Comprueba en el portal de Fabric que ves fshlabprod y fshlabmonitor.'
Write-Host '  2. python 01_seed_workspaces.py'
Write-Host "  Para pausar/reanudar: .\99_capacity.ps1 -Action suspend|resume -Role prod"
