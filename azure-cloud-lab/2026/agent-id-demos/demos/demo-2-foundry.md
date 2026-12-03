# Demo 2 · El rol que no viaja

**Puerta 2 · Foundry Agent Service + servidor MCP** · 3' + 30" de slide · Riesgo medio (propagación de RBAC) ·
Plan B: capturas de la slide 38 y clip de éxito de 20"

El agente `frasohome-returns` funcionaba en desarrollo. Al pasarlo a su identidad propia empieza a dar 403: el rol
de Storage estaba asignado a la identidad compartida del proyecto, y los roles no se transfieren.

---

## Teoría

### Dos identidades en un proyecto de Foundry

Al crear el primer agente de un proyecto, Foundry crea **dos identidades de agente, cada una con su blueprint**:

| | Identidad compartida del proyecto | Identidad propia del agente |
|---|---|---|
| Nombre en Entra | `<cuenta>-<proyecto>-AgentIdentity` | `<cuenta>-<proyecto>-<agente>-AgentIdentity` |
| En las demos | `aif-frasohome-<sufijo>-fs-agentes-prj-AgentIdentity` | `aif-frasohome-<sufijo>-fs-agentes-prj-frasohome-returns-AgentIdentity` |
| Cuándo se usa | Agentes del modelo anterior y agentes sin publicar | Modelo actual: cada agente nace con la suya · agentes publicados |
| Blueprint | Uno por proyecto | Uno por agente |
| Roles | **Los comparten todos los agentes del proyecto** | **Hay que asignarlos de nuevo** |

La identidad compartida es un atajo cómodo para desarrollar: das un rol una vez y funcionan todos los agentes del
proyecto. El problema llega cuando el agente pasa a su identidad propia (al publicarlo o al migrarlo al modelo
nuevo): para Azure son **dos sujetos distintos**, y la documentación lo dice claramente: los roles no se transfieren.

### El `agentIdentityId`

Es el **object id de la identidad propia del agente**: el id que recibe el rol en `az role assignment create`. En
la ficha del agente de Foundry aparece como identidad del agente; en la API de agentes, como
`instance_identity.principal_id`.

No lo confundas con el `appId` del blueprint del agente (`blueprint.client_id` en la API), que es otro número. En una
identidad de agente, object id y client id coinciden; en el blueprint, no. Ver
[conceptos §3](conceptos.md#3--los-ids-cuál-es-cuál).

### Qué herramientas usan la identidad del agente

Solo **dos tipos de herramienta** se autentican con la identidad del agente: **MCP** y **agente a agente**. La
conexión del proyecto se configura con autenticación *Agent identity* y un **audience**:

- El audience es el del **recurso final** (`https://storage.azure.com`), **no la URL del servidor MCP**.
- Con el audience equivocado, el RBAC puede estar perfecto y aun así fallar.

### El camino del token en esta demo

```
Usuario ─► frasohome-returns (Foundry)
              │  Foundry pide un token como la identidad del agente, audience https://storage.azure.com
              ▼
           fs-devoluciones-mcp (Container App)      ← no tiene identidad propia ni secretos
              │  reenvía ese mismo token a Storage
              ▼
           Storage · contenedor «devoluciones»      ← RBAC: ¿tiene esta identidad un rol de datos aquí?
```

El servidor MCP ([server.py](../apps/fs-devoluciones-mcp/server.py)) comprueba el audience, registra los claims
(`appid`, `oid`) y usa el token tal cual. Si Storage responde 403, la herramienta devuelve el error sin inventar
cifras: es lo que se ve en la traza.

### RBAC con mínimo privilegio

Ya que el rol se asigna desde cero, se hace bien: al `agentIdentityId`, con **scope de contenedor** y **rol de
datos**. Ver [conceptos §10](conceptos.md#10--rbac-para-agentes-tres-reglas).

---

## Preparación

Una vez, al montar el tenant (lo hace `python -m agentid desplegar`):

```powershell
python -m agentid apps                # servidor MCP ca-fs-devoluciones-mcp
python -m agentid foundry conexion    # conexión fs-devoluciones-mcp: remote tool, auth de identidad de agente, audience storage
python -m agentid foundry agente      # agente frasohome-returns con la herramienta MCP
```

Después, los ids de las dos identidades en `.env`:

```powershell
python -m agentid foundry identidades
```

Imprime las dos líneas, listas para copiar:

```
FOUNDRY_SHARED_IDENTITY_ID=<id>    # aif-frasohome-<sufijo>-fs-agentes-prj-AgentIdentity
FOUNDRY_AGENT_IDENTITY_ID=<id>     # aif-frasohome-<sufijo>-fs-agentes-prj-frasohome-returns-AgentIdentity
```

> Usa el **id de la identidad**, no el `appId` de su blueprint. Si te equivocas, `foundry antes` avisa con
> `Graph 404 Request_ResourceNotFound` al poner sponsors y atributo.

Estado de partida (también lo hace `ensayo reiniciar`):

```powershell
python -m agentid foundry antes
```

- `Storage Blob Data Reader` sobre `devoluciones` → **identidad compartida**.
- La identidad propia, sin rol.
- Sponsor de la identidad propia: grupo *FraSoHome · Plataforma de agentes*; `FraSoHome.Carril = Produccion`.

Comprueba que falla como debe:

```powershell
python -m agentid foundry preguntar
# · MCP fs-devoluciones.devoluciones_online → ... ERROR 403 AuthorizationPermissionMismatch
```

**Graba el clip de éxito** antes de la sesión: `demo2 arreglar`, espera 1–3 min, la pregunta en el playground con
el reloj visible, y `demo2 deshacer` para volver al estado de partida.

Ventanas abiertas:

- Foundry portal → proyecto `fs-agentes-prj` → agente **frasohome-returns** → playground.
- Azure portal → storage account `stfrasohome<sufijo>` → contenedor `devoluciones` → **Access control (IAM) →
  Role assignments**.
- Terminal con el venv activado y `az` autenticado como Nuria.

---

## Paso a paso

### 1 · Funcionaba (40")

En el playground:

```
¿Cuántas devoluciones online de iluminación tenemos registradas y por qué motivo?
```

La llamada a la herramienta falla: **403 AuthorizationPermissionMismatch** en la traza.

> *«En desarrollo contestaba perfectamente. Lo hemos pasado a su identidad propia, que es lo que se hace antes de
> producción.»*

### 2 · Por qué (50")

IAM del contenedor `devoluciones`:

- `Storage Blob Data Reader` → **identidad compartida del proyecto** ✅
- Identidad propia del agente → **nada**

> *«El rol está, pero asignado a otra identidad. Para Azure son dos sujetos distintos. El agente no ha perdido sus
> permisos: nunca fueron suyos.»*

### 3 · El arreglo, con mínimo privilegio (1')

Copia el `agentIdentityId` desde la ficha del agente en Foundry. Para tenerlo con los ids reales listo para teclear:

```powershell
python -m agentid demo2 comando
```

Imprime:

```bash
az role assignment create \
  --assignee-object-id "<agentIdentityId>" \
  --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Reader" \
  --scope "/subscriptions/<sub>/resourceGroups/rg-frasohome-agents/providers/Microsoft.Storage/storageAccounts/stfrasohome<sufijo>/blobServices/default/containers/devoluciones"
```

Tecléalo o ejecútalo con `python -m agentid demo2 arreglar`.

> El comando sale con `\` al final de cada línea (sintaxis bash). En PowerShell, cambia `\` por `` ` `` o escríbelo en
> una sola línea.

> *«Fijaos en el scope: el contenedor, no la cuenta ni el grupo de recursos. Y un rol de datos, no de control. Ya que
> asignamos roles desde cero, hagámoslo bien.»*

### 4 · El resultado (30", clip)

> *«La propagación de RBAC no es instantánea: aquí tenéis la misma pregunta hace diez minutos, con el rol ya
> propagado.»*

El clip responde con el recuento de devoluciones de iluminación por motivo. En directo tardaría 1–3 minutos:

```powershell
python -m agentid foundry preguntar
```

### Slide 18 · La lección

1. Antes de migrar o publicar, **exporta los roles de la identidad compartida**.
2. Reasígnalos al `agentIdentityId`, **con scope de recurso y roles de datos**.
3. Comprueba el **audience** de cada conexión MCP.

---

## Volver al estado de partida

```powershell
python -m agentid demo2 deshacer   # quita el rol de la identidad propia
# o todo a la vez:
python -m agentid ensayo reiniciar
```

## Si algo falla

| Síntoma | Causa | Qué hacer |
|---|---|---|
| Portal de Foundry: *Status unavailable · The agent identity or blueprint status could not be verified* | El agente apunta a una identidad que ya no existe en Entra (p. ej., tras un `cleanup` y recrear la cuenta con el mismo nombre, Foundry reutilizó un blueprint huérfano) | Borra el agente y el blueprint huérfano, `python -m agentid foundry agente`, y actualiza los ids con `foundry identidades` |
| `foundry antes`: `Graph 404 Request_ResourceNotFound` en sponsors | En `FOUNDRY_AGENT_IDENTITY_ID` está el `appId` del blueprint | `python -m agentid foundry identidades` y copia la línea que imprime |
| 403 después de `demo2 arreglar` | Propagación de RBAC | Espera 1–3 min (hasta 10). Por eso el éxito va en clip |
| `El token es para '…', no para 'https://storage.azure.com'` | Audience de la conexión equivocado | La conexión debe tener audience `https://storage.azure.com`. `python -m agentid foundry conexion` la recrea |
| `La llamada no trae token` | La conexión no usa autenticación de identidad de agente | Revisa la conexión `fs-devoluciones-mcp` en el proyecto |
| Responde con datos antes de arreglarlo | La identidad propia ya tenía el rol | `python -m agentid demo2 deshacer` |
