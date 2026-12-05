<#
.SYNOPSIS
  Crea (si faltan) las etiquetas de sensibilidad de la demo, las publica y guarda sus GUID. Idempotente.

.DESCRIPTION
  Las etiquetas de Purview no se pueden crear con las API de Fabric ni de Graph: hace falta el
  módulo ExchangeOnlineManagement (Security & Compliance PowerShell).
  Escribe .cache/etiquetas.json, que lee desplegar.py en el paso "etiquetas".

  Ejecútalo LA VÍSPERA como mínimo: la publicación de una etiqueta nueva puede tardar hasta 24 h
  en llegar a Fabric.

  -Upn y -Politica se toman de FS_ADMIN_UPN y FS_ETIQUETAS_POLITICA (.env o entorno) si no se pasan.

.EXAMPLE
  pwsh ./00-etiquetas.ps1
  pwsh ./00-etiquetas.ps1 -Upn admin@contoso.onmicrosoft.com -EnvFile .env.ensayo
#>
[CmdletBinding()]
param(
    [string] $Upn,
    [string[]] $Etiquetas = @('General', 'Confidencial'),
    [string] $Politica,
    [string] $Salida = (Join-Path $PSScriptRoot '.cache/etiquetas.json'),
    [string] $EnvFile = $(if ($env:FS_ENV_FILE) { $env:FS_ENV_FILE } else { Join-Path $PSScriptRoot '.env' })
)
$ErrorActionPreference = 'Stop'

# Lee .env sin pisar las variables que ya existen en el entorno (igual que fsdemo/config.py).
if (Test-Path $EnvFile) {
    foreach ($linea in Get-Content -Path $EnvFile -Encoding utf8) {
        if ($linea -match '^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=\s*(.*?)\s*$') {
            $clave, $valor = $Matches[1], $Matches[2]
            if ($valor -match '^([''"])(.*)\1$') { $valor = $Matches[2] } else { $valor = $valor -replace '\s+#.*$', '' }
            if (-not [Environment]::GetEnvironmentVariable($clave)) { Set-Item -Path "env:$clave" -Value $valor }
        }
    }
}
if (-not $Upn) { $Upn = $env:FS_ADMIN_UPN }
if (-not $Politica) { $Politica = if ($env:FS_ETIQUETAS_POLITICA) { $env:FS_ETIQUETAS_POLITICA } else { 'FS-Demo-Fabric' } }
if (-not $Upn) { throw 'Falta el UPN del administrador: pasa -Upn o define FS_ADMIN_UPN en .env.' }

if (-not (Get-Module -ListAvailable -Name ExchangeOnlineManagement)) {
    Write-Host '  + instalando ExchangeOnlineManagement (ámbito usuario)'
    Install-Module ExchangeOnlineManagement -Scope CurrentUser -Force
}
Import-Module ExchangeOnlineManagement
Connect-IPPSSession -UserPrincipalName $Upn -ShowBanner:$false

$descripciones = @{
    'General'      = 'Datos de FraSoHome que se pueden compartir con socios aprobados.'
    'Confidencial' = 'Datos de clientes de FraSoHome. No salen del tenant.'
}

$ids = [ordered]@{}
foreach ($nombre in $Etiquetas) {
    $etiqueta = Get-Label -Identity $nombre -ErrorAction SilentlyContinue
    if ($etiqueta) {
        Write-Host "  = etiqueta: $nombre"
    } else {
        $tooltip = if ($descripciones.ContainsKey($nombre)) { $descripciones[$nombre] } else { $nombre }
        # 'File' = ámbito "Files & other data assets", el que usa Fabric. Compruébalo en el portal de Purview.
        $etiqueta = New-Label -Name $nombre -DisplayName $nombre -Tooltip $tooltip -ContentType 'File, Email'
        Write-Host "  + etiqueta creada: $nombre"
    }
    # El GUID que usan Fabric y las API de MIP es el ImmutableId (normalmente igual a Guid).
    $guid = if ($etiqueta.ImmutableId) { $etiqueta.ImmutableId } else { $etiqueta.Guid }
    $ids[$nombre] = "$guid"
}

$politica = Get-LabelPolicy -Identity $Politica -ErrorAction SilentlyContinue
if (-not $politica) {
    New-LabelPolicy -Name $Politica -Labels $Etiquetas -ExchangeLocation All `
        -Comment 'Demo Fabric Policies (FraSoHome)' | Out-Null
    Write-Host "  + política de etiquetas creada y publicada para todos: $Politica"
} else {
    $publicadas = @($politica.Labels)
    $faltan = @($Etiquetas | Where-Object { $publicadas -notcontains $_ -and $publicadas -notcontains $ids[$_] })
    if ($faltan.Count -gt 0) {
        Set-LabelPolicy -Identity $Politica -AddLabels $faltan | Out-Null
        Write-Host "  + etiquetas añadidas a ${Politica}: $($faltan -join ', ')"
    } else {
        Write-Host "  = política de etiquetas: $Politica"
    }
}

New-Item -ItemType Directory -Force -Path (Split-Path $Salida) | Out-Null
$ids | ConvertTo-Json | Set-Content -Path $Salida -Encoding utf8
Write-Host "  = GUID guardados en $Salida"
$ids.GetEnumerator() | ForEach-Object { Write-Host "    $($_.Key): $($_.Value)" }

Disconnect-ExchangeOnline -Confirm:$false | Out-Null
