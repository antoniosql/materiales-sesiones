# Demos de Fabric Policies · FraSoHome

Despliegue **idempotente** de todo lo que necesitan las cuatro demos de la sesión *"Solo lo que está en la lista"* (Christmas Power Data Platform 2026). Parte de una **capacidad F ya iniciada** y crea o corrige todo lo demás. Puedes ejecutarlo tantas veces como quieras: lo que ya está bien se marca con `=` y solo se toca lo que falta o ha cambiado (`+`).

| Script | Para qué |
|---|---|
| `00-etiquetas.ps1` | Crea y publica las etiquetas **General** y **Confidencial** en Purview y guarda sus GUID |
| `desplegar.py` | Identidades, tenant settings, workspaces, datos, etiquetas, policy sets, activación, Git y el PR |
| `ensayar.py` | Ejecuta las demos 1–3 **como cada persona** y comprueba que pasa lo que dice el guion |
| `desactivar.py` | Desactiva los policy sets después del evento |
| `politicas/*.json` | **Las políticas como código.** Mismo formato que `policySet.json`, con marcadores en vez de GUID |
| `.env` | **Tu entorno:** tenant, capacidad, agencia, GitHub, token… (se crea copiando `.env.example`) |
| `config.yaml` | El escenario de la demo: personas, grupos, workspaces, lakehouses, tenant settings y policy sets |

## Qué crea

| Paso | Qué deja listo |
|---|---|
| `comprobar` | Identifica al ejecutor y comprueba que es Administrador de Fabric. Comprueba que la capacidad está activa, es F y **no está en West Europe, North Europe ni West US** |
| `identidades` | Usuarios **Nuria S., David L., Marta R. y Laura C.** (contraseñas en `.secrets/personas.json`), grupos `sg-fs-plataforma`, `sg-fs-ingenieria-datos` y `sg-fs-marketing-partners`, Nuria como *Fabric Administrator* y licencia Fabric (Free) si el tenant la tiene |
| `capacidad` | *(Opcional, con datos de Azure en la config)* Nuria y tú como administradores de la capacidad |
| `tenant` | *Policies (preview)*, *External data sharing*, etiquetas de sensibilidad, reglas de red de salida por workspace y creación de items de Fabric. **Nunca restringe** un setting que ya esté activado para toda la organización |
| `workspaces` | `FS-Ventas-Prod`, `FS-Stock-Prod`, `FS-Marketing-Prod`, `FS-Ecommerce-Sandbox` y `FS-Gobierno` en la capacidad, con los roles del guion |
| `datos` | `LH_Campanas_Marketing` (150 filas de campañas) y `LH_Clientes_Fidelizacion` (500 clientes ficticios). Tablas Delta escritas directamente en OneLake, sin notebooks. Los datos son deterministas |
| `etiquetas` | General en campañas y Confidencial en clientes |
| `politicas` | `ps_fs_capacidad_prod` (R0 y R1) y `ps_fs_tenant` (W0, W1 y E1) en `FS-Gobierno` |
| `activar` | Activa los dos sets: capacidad y tenant |
| `git` | Repo privado `frasohome-gobierno-fabric`, `FS-Gobierno` conectado y con commit, y **el PR abierto de la demo 4** (añade `@agenciaporto…` a E1, con un diff de una línea) |

## Requisitos

- **Python 3.11+** y **PowerShell 7**.
- Una cuenta con estos roles en el tenant de demo: **Global Administrator**, o bien User Administrator + Privileged Role Administrator + Fabric Administrator + Compliance Administrator. Además, debe ser **administradora de la capacidad**.
- La capacidad F **iniciada** y en una región soportada.
- Un **tenant de la agencia** para la demo 3 (vale otro tenant de demo). Si no tienes, la 3.1 saldrá como `REVISAR`.
- Para la demo 4: un **PAT de GitHub** *fine-grained*, limitado al repo, con Contents (RW), Pull requests (RW) y Metadata (R). Se lee de `GITHUB_TOKEN` (en `.env` o en el entorno) o de `gh auth token`.

## Cómo se usa

```powershell
cd <ruta-del-repo>\christmas-power-data-platform\2026\demo-fabric-policies
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # y rellena tu tenant, capacidad, agencia, GitHub y token

# 1) La víspera como mínimo: la publicación de etiquetas tarda hasta 24 h
pwsh .\00-etiquetas.ps1     # usa FS_ADMIN_UPN del .env

# 2) Despliegue. La primera vez pide login con device code.
python desplegar.py

# 3) Espera 15 minutos tras la activación (el resumen te dice hasta qué hora)
python ensayar.py --login       # una vez: login como cada persona, en una ventana privada
python ensayar.py               # ensayo completo: debe salir todo OK
```

**El día anterior al evento**, vuelve a ejecutar `python ensayar.py`. Deja eventos de permitido y bloqueado en el audit log para la demo 4, y en `.cache/ensayo-*.json` quedan los mensajes exactos de bloqueo para leerlos en directo.

**Plan B en directo:** `python ensayar.py --demo 1 --pausa` ejecuta cada paso cuando pulsas Enter y muestra la frase del guion.

**Después del evento:** `python desactivar.py`. No borra nada; para volver a activar: `python desplegar.py --solo activar`.

### Opciones útiles

```text
python desplegar.py --solo politicas --solo activar   # tras editar politicas/*.json
python desplegar.py --desde workspaces
python desplegar.py --sin-activar                     # despliega pero deja los sets inactivos
python desplegar.py --sin-git
python desplegar.py --forzar-datos                    # reescribe las tablas
python desplegar.py --resetear-claves                 # contraseñas nuevas para las personas
python desplegar.py --env .env.ensayo                 # otro entorno (vale en los tres scripts)
```

## Configuración

Hay dos ficheros, separados a propósito:

- **`.env`** (no se sube a Git): lo que cambia de un tenant a otro. Cópialo de `.env.example`. Son obligatorias `FS_TENANT_DOMINIO`, `FS_CAPACIDAD_NOMBRE` y `FS_AGENCIA_DOMINIO`, más `FS_GITHUB_PROPIETARIO` si usas Git. Una variable vacía toma el valor por defecto.
- **`config.yaml`** (versionado): el escenario de la demo, igual en cualquier tenant. Lee el `.env` con `${VARIABLE}` (obligatoria) o `${VARIABLE:-defecto}` (opcional).

Las variables que ya existan en el entorno ganan sobre las del `.env`, así que `$env:FS_CAPACIDAD_NOMBRE = "OTRA"` sirve para una ejecución puntual. Para tener varios entornos, usa `--env .env.otro` o define `FS_ENV_FILE` (también lo respeta `00-etiquetas.ps1`).

## Cómo se garantiza la idempotencia

- Todo se busca por nombre antes de crearlo: usuarios por UPN, grupos, workspaces, lakehouses, policy sets, la conexión y el repo.
- Las reglas se comparan **normalizadas** (sin importar el orden de condiciones y valores). Solo se reescriben si cambian, y el set solo se reactiva si cambió algo.
- Al cambiar reglas por la API de reglas, **primero se crean las nuevas y después se borran las viejas**. Así nunca queda un hueco con el set activo: sin R0, toda la capacidad quedaría bloqueada.
- Las tablas se escriben solo si no existen (o con `--forzar-datos`).
- La etiqueta solo se aplica si el item no la tiene. La API admite 25 llamadas por hora.
- Los roles de workspace y los tenant settings solo **añaden** lo que falta: no quitan accesos ni grupos existentes.
- `ensayar.py` limpia lo que crea (items `ensayo_*`, descripciones, red de salida, comparticiones) y, al empezar, borra restos de ensayos anteriores.
- El PR se crea una sola vez. Si `main` ya incluye el dominio (porque fusionaste el PR en un ensayo), avisa en lugar de duplicar.

No arranca procesos en segundo plano: todos los scripts terminan solos.

## Lo que está en preview o en beta (revisar antes del 11 de diciembre)

- **Policy sets:** el item está en preview y la API de reglas en **beta** (`?beta=true`). La documentación no es coherente: el esquema de la definición admite `ItemCreation` y `ExternalDataSharing`, y la API de reglas `ItemCreation` y `WorkspaceSettingsEditing`. Por eso el modo `auto` prueba primero `updateDefinition` y, si falla, la API de reglas regla a regla. Si una regla no entra, el despliegue lo dice y `ensayar.py` avisa.
- **Compartición externa (E1):** se anunció como *coming soon*. Si tu tenant rechaza la regla, usa el plan B del guion.
- **Desactivación por API:** el endpoint de `desactivar.py` no aparece en la referencia. Si falla, te dice cómo hacerlo en el Policies center.
- **Conexión de GitHub en Fabric:** el cuerpo de creación sigue el formato `GitHubSourceControl`. Si falla, créala en *Manage connections* y pon su id en `FS_FABRIC_CONNECTION_ID`.
- **Etiquetas:** el ámbito `File, Email` corresponde a *Files & other data assets*. Compruébalo en Purview si Fabric no las muestra.
- **Bloqueo en `ensayar.py`:** se detecta por un 403 o un mensaje que menciona la política. Revisa el texto real en `.cache/ensayo-*.json`.

## Si falla la autenticación

Por defecto se usa el cliente público de Azure CLI. Si alguna llamada devuelve `InsufficientScopes`, o un 403 en Graph al asignar roles, registra tu propia app y pon su id en `FS_CLIENT_ID` (`.env`). La app debe ser pública (*Allow public client flows* = Yes) y tener estos permisos delegados:

- **Fabric:** `Workspace.ReadWrite.All`, `Item.ReadWrite.All`, `Tenant.ReadWrite.All`, `Capacity.ReadWrite.All`, `Connection.ReadWrite.All`, `Lakehouse.ReadWrite.All`.
- **Graph:** `User.ReadWrite.All`, `Group.ReadWrite.All`, `RoleManagement.ReadWrite.Directory`, `Organization.Read.All`.
- **Azure Storage:** `user_impersonation`.
- **Azure Service Management:** `user_impersonation`.

Los tokens se guardan en `.cache/msal_*.json` y las contraseñas en `.secrets/personas.json`. Las dos carpetas y `.env` están en `.gitignore`.
