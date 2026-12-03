# Demo 3 · Sin secretos

**Puerta 3 · Agente propio en Container Apps** · 4' · Riesgo medio · Plan B: capturas de la slide 39

`fs-triage-devoluciones` es un agente Python que clasifica los correos del buzón de devoluciones. No tiene ningún
secreto: ni en el código, ni en variables de entorno, ni en Key Vault. Su credencial es la propia infraestructura.

---

## Teoría

### El blueprint lo crea IT

En la puerta 3 nadie crea el blueprint por ti. IT crea **un blueprint por familia de agentes**, con su credencial,
sus sponsors y sus owners, y de él cuelgan las identidades de cada agente:

| Pieza | En la demo | Quién responde |
|---|---|---|
| Blueprint | **FraSoHome · Agentes de operaciones** | Sponsor: grupo *FraSoHome · Plataforma de agentes* · Owners: Nuria y David |
| Credencial del blueprint | Federated credential que confía en la managed identity `id-fs-triage` | — |
| Identidad de agente | **fs-triage-devoluciones** | Sponsor: **Lucía M.** (negocio) · Owner: **David L.** (técnico) · `Carril = Produccion` |

Owner técnico y sponsor de negocio, personas distintas: si son la misma, hay un problema cuando esa persona se va.
Ver [conceptos §4](conceptos.md#4--owner-sponsor-y-manager).

### Qué credencial para el blueprint

| Credencial | ¿Producción? |
|---|---|
| Managed identity como federated credential | ✅ **La recomendada** |
| Certificado | ✅ Si el agente no corre en Azure |
| Secreto | ❌ Solo desarrollo, lo dice la propia documentación |
| API key del servicio | ❌ Se salta Entra entero |

Si el agente corre en AWS o GCP, también hay federación: sin secretos no es solo para Azure.

### Federated credential

Una federated credential le dice a Entra: «confía en los tokens que emita este *issuer* para este *subject*». La del
blueprint ([agentes.py](../src/agentid/agentes.py)):

| Campo | Valor | Significado |
|---|---|---|
| `issuer` | `https://login.microsoftonline.com/<tenant>/v2.0` | Tokens emitidos por el propio Entra del tenant |
| `subject` | `principalId` de `id-fs-triage` | Solo los tokens de esa managed identity |
| `audiences` | `api://AzureADTokenExchange` | Token pedido expresamente para intercambiarlo |

### El flujo de token en tres pasos

Es el flujo **autónomo** de Agent ID. Está en [identity.py](../apps/fs-triage-devoluciones/src/identity.py), marcado
con `[1]`, `[2]` y `[3]`:

```
 Container App ca-fs-triage
   │
   │ [1] La managed identity pide un token para api://AzureADTokenExchange (IMDS)
   ▼
 Entra ── token de la MI
   │
   │ [2] El BLUEPRINT pide un token de intercambio (T1)
   │     client_id = appId del blueprint · client_assertion = token de la MI
   │     fmi_path = client id de la identidad de agente  ← «en nombre de qué identidad»
   ▼
 Entra ── T1
   │
   │ [3] La IDENTIDAD DE AGENTE pide su token para el recurso
   │     client_id = client id de la identidad · client_assertion = T1
   │     scope = https://storage.azure.com/.default
   ▼
 Entra ── evalúa acceso condicional y riesgo, deja rastro ── token del agente ──► Storage
```

- **`fmi_path`** es la clave: el blueprint pide el token intermedio *para una identidad concreta*. Un blueprint con
  varias identidades hijas usa la misma credencial para todas.
- El sujeto del token final es la **identidad de agente**, no la managed identity. Por eso los roles se asignan al
  `agentIdentityId` y nunca a la MI: la MI es la credencial; el sujeto es el agente.
- En el paso 3 Entra puede decir que no. **Con una API key, nadie puede decir que no.** Es la base de la demo 4.

Variables de entorno del contenedor ([apps.bicep](../infra/apps.bicep)), ninguna secreta:

| Variable | Qué es |
|---|---|
| `AZURE_CLIENT_ID` | Client id de la managed identity `id-fs-triage` |
| `BLUEPRINT_APP_ID` | `appId` del blueprint |
| `AGENT_IDENTITY_CLIENT_ID` | Client id de la identidad de agente (igual a su object id) |
| `TOKEN_TTL_SECONDS` | 120: renueva el token cada 2 minutos para que el bloqueo de la demo 4 se vea sin reiniciar |

### El rastro: dos inicios de sesión

Cada petición deja **dos** inicios de sesión en Entra:

1. El **blueprint** contra *AAD Token Exchange Endpoint* (paso 2).
2. La **identidad de agente** contra *Azure Storage* (paso 3), con `agentType = agenticAppInstance` y el blueprint
   como `parentAppId`.

---

## Preparación

Lo monta `python -m agentid desplegar`. Paso a paso:

```powershell
python -m agentid infra        # managed identity id-fs-triage, Storage sin claves, entorno de Container Apps
python -m agentid datos        # 18 correos al contenedor buzon-devoluciones
python -m agentid blueprint    # blueprint + principal + federated credential sobre id-fs-triage
python -m agentid identidad    # fs-triage-devoluciones: sponsor Lucía, owner David, Carril = Produccion
python -m agentid rbac         # roles de datos a la IDENTIDAD DE AGENTE (nunca a la MI)
python -m agentid imagenes     # az acr build de las dos apps
python -m agentid apps         # ca-fs-triage, sin ingress
```

Los roles de `rbac`, con scope de contenedor:

| Rol | Contenedor | Para |
|---|---|---|
| `Storage Blob Data Reader` | `buzon-devoluciones` | Leer los correos |
| `Storage Blob Data Contributor` | `triage-resultados` | Escribir la clasificación y el resumen diario |

Comprueba que funciona:

```powershell
python -m agentid demo4 logs
# ✔ correo-00X.json → R04 Daño en transporte …
# Resumen diario actualizado (N correos)
```

`python -m agentid ensayo reiniciar` vacía `triage-resultados` y reinicia el contenedor: el agente vuelve a procesar
el buzón desde el principio y hay actividad que enseñar.

Ventanas abiertas:

- Entra admin center → **Agent ID → Agent identity blueprints → FraSoHome · Agentes de operaciones**.
- VS Code con `apps/fs-triage-devoluciones/src/identity.py`.
- Azure portal → Container App **ca-fs-triage → Log stream**.
- Entra → **Sign-in logs**, filtro *Agent type = Agent Identity*.
- Microsoft 365 admin center → **Agents** (registro de agentes de Agent 365).

---

## Paso a paso

### 1 · El blueprint de IT (1')

Abre **FraSoHome · Agentes de operaciones**:

- Creado por Nuria (IT).
- **Credenciales:** ningún secreto ni certificado. Una federated credential que confía en `id-fs-triage`.
- **Sponsors:** grupo *FraSoHome · Plataforma de agentes*.
- **Identidades hijas:** `fs-triage-devoluciones`, con **Lucía M.** como sponsor y **David L.** como owner.

> *«David es owner porque es quien sabe cambiarlo; Lucía es sponsor porque es a quien le importa que funcione.»*

### 2 · El código (1')

En `identity.py`, señala tres líneas, sin leerlo entero:

1. `[1]` El token de la managed identity.
2. `[2]` El `fmi_path` con el client id de la identidad de agente.
3. `[3]` El `scope` final: `https://storage.azure.com/.default`.

> *«No hay ningún secreto en este fichero, ni en variables de entorno ni en Key Vault. La credencial es la propia
> infraestructura.»*

### 3 · Funciona, y queda rastro (1')

*Log stream* de `ca-fs-triage` (o `python -m agentid demo4 logs`): el agente procesa un correo y escribe la
clasificación.

Cambia a los **Sign-in logs**: el inicio de sesión de `fs-triage-devoluciones`, con *Agent type = Agent Identity* y
su **blueprint padre**.

### 4 · Los tres juntos (1')

Registro de agentes de Agent 365: **los tres agentes de FraSoHome en la misma lista**, el de Copilot Studio, el de
Foundry y el del contenedor, cada uno con su identidad y su sponsor.

> *«Tres puertas distintas, una sola lista. Esto es lo que le enseñáis al CISO.»*

*(Si vas tarde, este paso se salta y se cuenta en la slide 32.)*

---

## Si algo falla

| Síntoma | Causa | Qué hacer |
|---|---|---|
| `AADSTS700016` / `AADSTS7000112` en el paso 2 | La federated credential no apunta al `principalId` de `id-fs-triage`, o el blueprint está deshabilitado | `python -m agentid blueprint` la revisa y la crea si falta |
| `AADSTS70021` en el paso 2 | El `subject` no coincide con la MI que usa el contenedor | `AZURE_CLIENT_ID` de `ca-fs-triage` debe ser el client id de `id-fs-triage` |
| `⚠ Storage ha respondido 403` | El rol no está en la identidad de agente o no se ha propagado | `python -m agentid rbac` y espera 5–10 min |
| `Sin correos nuevos` en bucle | Ya procesó todo el buzón | `python -m agentid ensayo reiniciar` |
| `🛑 Entra ha denegado el token del agente: … 53003` | El agente sigue comprometido de la demo 4 | `python -m agentid demo4 descartar` y espera ~4 min |
| No hay logs: la app está parada | `pausa parar` | `python -m agentid pausa arrancar` |
