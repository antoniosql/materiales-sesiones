# Conceptos de Microsoft Entra Agent ID

La teoría que usan las cuatro demos. Las tablas resumen lo que cuenta la sesión (slides 6–29) y lo que se comprobó
en un tenant real el 27/11/2026 ([DESPLIEGUE.md §8](../DESPLIEGUE.md)).

---

## 1 · Por qué no basta con un service principal

Hasta ahora, un agente que tenía que llamar a una API usaba un **app registration** con su service principal y un
secreto. Eso deja varios huecos:

- **Nadie responde por él.** Un service principal puede tener owners técnicos, pero no tiene un responsable de
  negocio. Cuando quien lo creó cambia de equipo, el agente sigue funcionando y nadie se entera.
- **Credenciales sueltas.** Cada agente lleva su secreto. Con decenas de agentes, decenas de secretos que rotar.
- **No se distingue de una aplicación.** Para el acceso condicional y para los logs, un agente era una app más.
- **No hay ciclo de vida.** Nada lo deshabilita si deja de usarse.

Agent ID convierte al agente en un **tipo de identidad propio** del directorio, con su responsable, sus políticas y
su ciclo de vida.

---

## 2 · El modelo: blueprint → identidad de agente → usuario de agente

| Pieza | Qué es | En Graph | Analogía |
|---|---|---|---|
| **Blueprint** (*agent identity blueprint*) | La plantilla de una familia de agentes. **Guarda las credenciales** y es donde se aplican las políticas comunes | `applications` con `@odata.type = agentIdentityBlueprint` | La clase |
| **Blueprint principal** | La representación del blueprint dentro del tenant | `servicePrincipals` de tipo `agentIdentityBlueprintPrincipal` | — |
| **Identidad de agente** (*agent identity*) | La instancia en runtime: **pide tokens y recibe roles** | `servicePrincipals` de tipo `agentIdentity` | El objeto |
| **Usuario de agente** (*agent user*) | Opcional. Una cuenta de usuario cuando el agente tiene que «ser alguien» en Microsoft 365: buzón, Teams, licencia | `users` | El empleado digital |

Dos ideas de diseño:

1. **Las credenciales viven en el blueprint**, no en cada agente. Una sola federated credential sirve para todas
   las identidades hijas.
2. **Las políticas del blueprint las heredan todas sus identidades**, incluidas las que todavía no existen.

> **Se gobierna la plantilla, se responde por la instancia:** un blueprint por familia de agentes, aprobado por IT,
> y un sponsor por cada identidad.

Cada plataforma resuelve el blueprint a su manera (las «tres puertas»):

| Plataforma | Blueprint |
|---|---|
| Copilot Studio | Uno **global de Microsoft**: *Microsoft Copilot Studio agent identity blueprint*. Todos los agentes de Copilot Studio del tenant cuelgan de él |
| Foundry Agent Service | Foundry crea los suyos: **uno por proyecto** (identidad compartida) **y uno por agente** (identidad propia) |
| Agente propio | **Lo creas tú**, con la credencial que elijas. En la demo 3, `FraSoHome · Agentes de operaciones` |

---

## 3 · Los ids: cuál es cuál

Cada pieza tiene varios identificadores y es fácil copiar el que no es. Es el error más habitual al preparar estas
demos.

| Id | De qué | Para qué se usa | Ejemplo en la demo |
|---|---|---|---|
| **`agentIdentityId`** | El object id de la **identidad de agente** | Asignarle roles de Azure (RBAC), sponsors, owners y atributos. Es el que va en `--assignee-object-id` | `FOUNDRY_AGENT_IDENTITY_ID` |
| Client id de la identidad de agente | La misma identidad, al pedir tokens | `client_id` del último paso del flujo de token y `fmi_path` | `AGENT_IDENTITY_CLIENT_ID` en `ca-fs-triage` |
| `appId` del blueprint | El blueprint, como aplicación | `client_id` del paso intermedio del flujo de token. Aparece en la identidad como **`agentIdentityBlueprintId`** | `BLUEPRINT_APP_ID` en `ca-fs-triage` |
| Object id del blueprint | El objeto `application` | Gestionar el blueprint por Graph (federated credentials, owners, sponsors) | — |
| Object id del blueprint principal | El service principal del blueprint | Lo ves en los sign-in logs del paso intermedio | — |
| `principalId` de una managed identity | La MI del contenedor | `subject` de la federated credential del blueprint | `id-fs-triage` |
| `clientId` de una managed identity | La misma MI, al pedir tokens | `AZURE_CLIENT_ID` del contenedor | `id-fs-triage` |

Lo que conviene recordar:

- **En una identidad de agente, el object id y el client id coinciden.** No hay un `application` detrás: la
  identidad es solo un service principal, y su `appId` es su propio `id`.
- **El `appId` del blueprint es otro número.** Si lo usas donde va el `agentIdentityId`, Graph responde
  `404 Request_ResourceNotFound` (al poner sponsors o atributos) o el rol se asigna a quien no es.
- En la API de agentes de Foundry, cada versión de un agente trae los dos:
  - `instance_identity.principal_id` → el **`agentIdentityId`**.
  - `blueprint.client_id` → el `appId` del blueprint. `blueprint.principal_id` → el object id del blueprint principal.
- `python -m agentid foundry identidades` imprime directamente las líneas `FOUNDRY_SHARED_IDENTITY_ID=…` y
  `FOUNDRY_AGENT_IDENTITY_ID=…` para el `.env`, con el `agentIdentityId` correcto.

Comprobar qué es un id:

```powershell
az rest --method get --url "https://graph.microsoft.com/beta/servicePrincipals/<id>?`$select=id,displayName,agentIdentityBlueprintId"
```

Si responde con `"@odata.type": "#microsoft.graph.agentIdentity"`, es un `agentIdentityId`. Si da 404, prueba
`applications(appId='<id>')`: probablemente sea un blueprint.

---

## 4 · Owner, sponsor y manager

| | Owner | Sponsor | Manager |
|---|---|---|---|
| Para qué | Administración técnica | **Responsabilidad de negocio** | Jerarquía |
| ¿Obligatorio? | No | **Sí, al crear** identidades y blueprints | No |
| Puede | Cambiar credenciales y configuración, rehabilitar y restaurar | Deshabilitar, decidir renovaciones, pedir accesos | Pedir accesos para sus agentes |
| No puede | — | **Rehabilitar ni restaurar** lo que deshabilita | Modificar ni borrar |
| ¿Puede ser un grupo? | No | **Sí**: grupos de Microsoft 365 o dinámicos, hasta 5 | No |

- El **sponsor** es la persona a la que se llama cuando el agente hace algo raro. Puede apagarlo pero no volver a
  encenderlo: es un freno de emergencia, no un interruptor.
- **Owner técnico y sponsor de negocio, mejor personas distintas.** En la demo 3, David (desarrollador) es owner y
  Lucía (negocio) es sponsor.
- **Persona más grupo como sponsors.** La persona da la cara; el grupo hace que el sponsor sobreviva al siguiente
  cambio de organigrama.

> Un agente sin sponsor no es un agente: es una incidencia esperando fecha. Y un sponsor que cambió de equipo es una
> incidencia con la fecha ya pasada.

---

## 5 · Tres flujos de token, tres sujetos distintos

| Flujo | Sujeto del token | A quién se aplica el acceso condicional | En las demos |
|---|---|---|---|
| **Autónomo** (app-only) | La identidad de agente | Al agente (o a su blueprint) | Demo 3 y demo 4: `fs-triage-devoluciones` |
| **En nombre de usuario** (OBO) | El usuario | **Al usuario**, no al agente | Demo 1: el Asistente responde a Álvaro en Teams con el token de Álvaro |
| **Como usuario de agente** | La cuenta de usuario del agente | A la cuenta de usuario del agente | No se usa |

En OBO, una política escrita para el agente no se aplica, y el riesgo de ID Protection se atribuye al usuario.

---

## 6 · Atributos de seguridad personalizados

### Qué son

Pares clave-valor que se guardan sobre objetos del directorio (usuarios, service principals y, por tanto,
identidades de agente). Se agrupan en **conjuntos de atributos** y pueden limitarse a una lista de valores
predefinidos. En las demos:

| | Valor |
|---|---|
| Conjunto | `FraSoHome` |
| Atributo | `Carril` (texto, un solo valor, solo valores predefinidos) |
| Valores | `Playground` · `Equipo` · `Produccion` · `Enterprise` |
| Id para filtros | `FraSoHome_Carril` |

Los cuatro valores son los **carriles de gobierno** del Bizz Summit 2026: cuánto control necesita un agente según
lo cerca que está de producción.

### Por qué un atributo de seguridad y no una etiqueta cualquiera

- **Tienen permisos propios.** Solo los gestionan quienes tienen *Attribute Definition Administrator* (definir) o
  *Attribute Assignment Administrator* (asignar). **Ni Global Administrator los tiene por defecto.** Quien crea o
  configura un agente no puede cambiar su carril para saltarse una política.
- **No los lee cualquiera**: un usuario normal del directorio no los ve. Son datos para decisiones de seguridad, no
  para mostrar.
- **El acceso condicional puede filtrar por ellos.** Las políticas se escriben contra el atributo, no contra una
  lista de agentes.

### Para qué sirven en Agent ID

1. **Acceso condicional sin listas.** CA-AG-01 aplica a «agentes con `Carril = Produccion`». Un agente nuevo que nace
   con el atributo correcto **queda cubierto desde el primer día**, sin que nadie tenga que añadirlo a la política.
2. **Separar entornos.** CA-AG-02 impide que un agente de `Playground` llegue a recursos de producción (Storage),
   aunque alguien le haya dado un rol por error.
3. **Inventario y auditoría.** Permite listar qué agentes están en producción y quién los responde.

La regla que usa la política (generada por [atributos.py](../src/agentid/atributos.py)):

```
CustomSecurityAttribute.FraSoHome_Carril -eq "Produccion"
```

> **Trampa comprobada:** en la condición de la política, `includeAgentIdServicePrincipals` debe ir **vacío**. Con
> `["All"]`, el filtro por atributo se suma a «todos» y la política alcanza a cualquier agente.

---

## 7 · Acceso condicional para agentes

| | Identidades de agente | Cuentas de usuario de agente |
|---|---|---|
| Cómo se seleccionan | Todas · Seleccionadas · Por **atributo de seguridad** · Por **blueprint** | Todas · Seleccionadas · Por atributo (preview) |
| Condiciones | Solo **riesgo del agente** (preview) | Riesgo, entorno de ejecución, dispositivo, red (preview) |
| Controles | **Solo bloquear** | Bloquear, o exigir dispositivo compatible |

Cuatro trampas:

1. **Solo bloquear.** No hay MFA para un agente: no hay nadie al otro lado para resolverlo.
2. **En OBO el sujeto es el usuario**: la política del agente no se aplica.
3. **«Todos los usuarios» no incluye las cuentas de usuario de agente.** Hay que incluirlas de forma explícita.
4. **Un agente con API keys se salta todo esto.** El acceso condicional se evalúa cuando Entra emite un token; si el
   agente no pide tokens a Entra, no hay nada que evaluar.

Las políticas de las demos:

| Política | Agentes | Condición | Recursos | Control | Estado |
|---|---|---|---|---|---|
| **CA-AG-01** | `Carril = Produccion` | Riesgo del agente **alto** | Todos | Bloquear | Activa |
| **CA-AG-02** | `Carril = Playground` | — | Azure Storage | Bloquear | Report-only |

---

## 8 · ID Protection para agentes

- **Detecciones:** reconocimiento del directorio, picos de inicios de sesión, acceso a recursos fuera de lo
  habitual, credenciales nuevas añadidas al blueprint y usadas…
- **Learning mode** para los agentes recién creados, para no ahogarse en falsos positivos.
- **Acciones del administrador:** confirmar comprometido, confirmar seguro, descartar o deshabilitar.
- **En OBO** el riesgo se atribuye al usuario, no al agente.

*Confirmar comprometido* sube el riesgo a **alto** al momento. Con CA-AG-01, el agente se queda fuera en su
siguiente petición de token. Volver a dejarlo entrar es una decisión explícita: confirmar seguro.

---

## 9 · Ciclo de vida

### Política de inactividad por defecto (sin licencia)

> **Día 0** · sin tokens → **Día 60** · aviso a sponsors y owners → **Día 90** · se deshabilita → **Día 455** · se borra

Inactivo significa que **no ha pedido tokens**, no que no haya consumido el modelo. Se activa en el portal (Entra →
ID Governance → Lifecycle Workflows → Lifecycle policies → Agent ID), con un buzón de fallback para los agentes sin
sponsor.

### Políticas personalizadas

- El sponsor **reconfirma** cada N días (de 30 a 730) que el agente sigue haciendo falta: es la revisión de acceso
  de un agente.
- **Mínimo de sponsors**: un agente con un solo sponsor queda marcado.
- Acción: deshabilitar, borrar o las dos.

### Lifecycle Workflows: tareas para sponsors

Disponibles en workflows de **mover** (cambio de puesto o departamento) y de **leaver** (salida):

| Tarea | Mover | Leaver |
|---|---|---|
| Avisar al manager | ✅ | ✅ |
| Avisar a los co-sponsors | ✅ | ✅ |
| Transferir los sponsorships al manager | ⚠️ No recomendado | ✅ |

En un **mover**, avisa pero no transfieras: si Marta pasa a e-commerce y transfieres, el agente de tiendas acaba con
la responsable de e-commerce como sponsor y has cambiado una incidencia por otra.

---

## 10 · RBAC para agentes: tres reglas

1. **Asigna al `agentIdentityId`.** Nunca a la identidad compartida ni a la managed identity del contenedor: la MI
   es la credencial; el sujeto es el agente.
2. **Scope de recurso** (el contenedor), no la cuenta, el grupo de recursos ni la suscripción.
3. **Roles de datos** (`Storage Blob Data Reader`…), no de control (`Contributor`). Los de Cosmos DB se asignan con
   su propio comando.

```powershell
az role assignment create `
  --assignee-object-id "<agentIdentityId>" `
  --assignee-principal-type ServicePrincipal `
  --role "Storage Blob Data Reader" `
  --scope "<id de la storage account>/blobServices/default/containers/<contenedor>"
```

`--assignee-principal-type ServicePrincipal` evita que `az` busque el id en Graph, que puede tardar en ver una
identidad recién creada.

---

## 11 · Licencias (noviembre de 2026)

| Funcionalidad | Qué hace falta |
|---|---|
| Política de inactividad por defecto | Ninguna licencia |
| Acceso condicional para agentes | M365 E7, **o** Agent 365 + Entra ID P1 (o M365 E3) |
| Tareas de sponsor, access packages, políticas de ciclo de vida personalizadas | M365 E7, **o** Agent 365 + Entra ID P1 (o M365 E3) |
| ID Protection para agentes | Requerirá Agent 365 |
