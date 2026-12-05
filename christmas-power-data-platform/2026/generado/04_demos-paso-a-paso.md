# Gobierna Microsoft Fabric con las nuevas Fabric Policies — Demos paso a paso

> Cómo preparar y ejecutar las cuatro demos. El contexto de cada una está en `03_slides.md` y la escaleta completa en `02_guion-sesion.md`.
> El tenant se monta con el código de `C:\dev\christmas-power-data-platform\2026\demo-fabric-policies` (`desplegar.py`, `ensayar.py`, `desactivar.py`).

## Resumen

| Demo | Min | Persona en pantalla | Política | Ámbito | Policy set | Comprobación en `ensayar.py` |
|---|---|---|---|---|---|---|
| 1 · Quién crea qué | 06:00–09:30 (3'30") | Nuria → Marta → David | Item creation | Capacidad `FS-PROD` | `ps_fs_capacidad_prod` | 1.1 · 1.2 · 1.3 · 1.4 |
| 2 · Ajustes de workspace | 09:30–10:45 (1'15") | Nuria → Marta | Workspace settings editing | Tenant | `ps_fs_tenant` | 2.1 · 2.2 |
| 3 · Compartir fuera | 10:45–13:30 (2'45") | Nuria → Laura | External data sharing | Tenant | `ps_fs_tenant` | 3.1 · 3.2 · 3.3 |
| 4 · Gobierno como código | 13:30–15:45 (2'15") | Navegador de GitHub → Nuria → Purview | — | — | `ps_fs_tenant` | (PR + audit log del ensayo) |

**Regla de oro en directo: no se activa nada.** Los dos policy sets están activos desde al menos una hora antes. Cualquier activación tarda hasta 15 minutos y puede cambiar el resultado de las demos.

---

## Preparación

### Una semana antes

- [ ] `.env` con el **dominio real** del tenant de demo (`frasohome.onmicrosoft.com` no existe como tenant), la capacidad, el tenant de la agencia y tu usuario de GitHub.
- [ ] `pwsh .\00-etiquetas.ps1 -Upn <tu admin>`. La publicación de las etiquetas tarda hasta 24 h.
- [ ] `python desplegar.py` hasta que todo salga con `=`, y apunta los avisos.
- [ ] `python ensayar.py --login`: login de cada persona en una **ventana privada** (las contraseñas están en `.secrets/personas.json`).
- [ ] `python ensayar.py` con **los 9 pasos en OK**. Si algo sale FALLO o REVISAR, mira `.cache/ensayo-*.json`.
- [ ] Crea un **perfil de navegador por persona** (Edge o Chrome): *Nuria*, *David*, *Marta* y *Laura*, cada uno con su sesión iniciada en `app.fabric.microsoft.com`. Pon a cada perfil un color de tema distinto: así se ve en pantalla quién es quién.
- [ ] Graba los **clips de respaldo** (≤60 s cada uno, a 1080p) y guárdalos en local:
  - `clip1-item-creation.mp4`: pasos 4, 5 y 7 de la demo 1
  - `clip2-workspace-settings.mp4`: pasos 2 y 3 de la demo 2
  - `clip3-external-sharing.mp4`: pasos 3, 4 y 5 de la demo 3
- [ ] Haz **captura del mensaje de bloqueo** de cada paso bloqueado y pégalas en las slides ocultas 15b y 15c (PR y audit log).

### La víspera (10 dic)

- [ ] `python desplegar.py`: todo con `=`. Si cambia algo y se reactiva un set, espera 15 minutos.
- [ ] `python ensayar.py`: 9/9 OK. **Este ensayo deja los eventos de auditoría que enseñarás en la demo 4.**
- [ ] En el portal de Purview, guarda la búsqueda de auditoría (ver demo 4, paso 4) y comprueba que ya aparecen los eventos de Marta.
- [ ] Comprueba que el PR `demo/agencia-porto` sigue **abierto y sin fusionar**.

### 1 hora antes

- [ ] `python desplegar.py --solo politicas --solo activar`: los dos sets en `= activo`.
- [ ] Cierra todo lo que no uses. Notificaciones de Windows, Teams y Outlook en silencio.
- [ ] Abre las pestañas en este orden (Ctrl+1…9 en cada ventana):

| Ventana / perfil | Pestaña | URL o ruta |
|---|---|---|
| Nuria | 1 · Policy set de capacidad | `FS-Gobierno` → `ps_fs_capacidad_prod` |
| Nuria | 2 · Policy set de tenant | `FS-Gobierno` → `ps_fs_tenant` |
| Nuria | 3 · Policies center | OneLake catalog → **Govern** → **Policies** |
| Marta | 1 · Producción de Ventas | workspace `FS-Ventas-Prod` |
| Marta | 2 · Sandbox | workspace `FS-Ecommerce-Sandbox` |
| Marta | 3 · Ajustes del sandbox | `FS-Ecommerce-Sandbox` → *Workspace settings* |
| David | 1 · Producción de Ventas | workspace `FS-Ventas-Prod` |
| Laura | 1 · Marketing | workspace `FS-Marketing-Prod` |
| Navegador personal | 1 · PR | `github.com/<tú>/frasohome-gobierno-fabric/pulls` |
| Navegador personal | 2 · Auditoría | Portal de Purview → **Audit** → búsqueda guardada |

- [ ] Zoom del navegador al **125 %** en todos los perfiles.
- [ ] Terminal abierta en la carpeta del código, por si toca el plan B (`ensayar.py --pausa`).

### 10 minutos antes

- [ ] Recarga las pestañas de Marta, David y Laura para que no estén caducadas.
- [ ] Comprueba que en `FS-Ventas-Prod` y `FS-Ecommerce-Sandbox` **no quedan items `ensayo_*`** (los borra `ensayar.py`, pero si cortaste un ensayo pueden quedar).

---

## Demo 1 — Quién crea qué en producción (Item creation)

**Objetivo:** que se vea que la misma persona puede o no crear según el workspace, y que ni el ingeniero crea lo que no está en la lista.

**Estado de partida**
- `ps_fs_capacidad_prod` **activo** en la capacidad `FS-PROD`, con dos reglas:
  - `R0-resto-de-la-capacidad`: Workspaces *Is none of* `FS-Ventas-Prod`, `FS-Stock-Prod`
  - `R1-ingenieria-datos-prod`: Grupo *Is any of* `sg-fs-ingenieria-datos` **Y** Workspaces *Is any of* `FS-Ventas-Prod`, `FS-Stock-Prod` **Y** Tipo *Is any of* Lakehouse, Notebook, DataPipeline, Warehouse
- Marta: Contributor en `FS-Ventas-Prod` y Admin en `FS-Ecommerce-Sandbox`. **No** está en el grupo de ingeniería.
- David: en `sg-fs-ingenieria-datos` y Contributor en `FS-Ventas-Prod`.

**Paso a paso**

| # | Ventana | Qué haces (clic a clic) | Qué se ve | Qué dices |
|---|---|---|---|---|
| 1 | Nuria · pestaña 1 | Ya estás dentro de `ps_fs_capacidad_prod`. Señala con el ratón el **ámbito** (capacidad `FS-PROD`) y el estado **Active** | El editor del policy set con sus tres políticas | "Esto es un item más del workspace. Su ámbito es la capacidad de producción y está activo desde antes de empezar, porque tarda hasta quince minutos en aplicarse." |
| 2 | Nuria | Abre la política **Item creation**. Está en modo **Advanced**. Despliega la regla **R1** | Tres condiciones: grupo, workspaces y tipo de item | "Tres condiciones unidas con Y: quién, dónde y qué. Las tres tienen que cumplirse." |
| 3 | Nuria | Despliega la regla **R0** | Una sola condición: Workspaces *Is none of* Ventas-Prod, Stock-Prod | "**Esta es la regla más importante de la sesión.** Sin ella, al activar R1, nadie podría crear nada en ningún workspace de la capacidad. Por eso se llama R0: es la primera que escribo." |
| 4 | **Marta** · pestaña 1 (`FS-Ventas-Prod`) | **+ New item** → busca **Notebook** → selecciónalo | **Bloqueado.** Lee el mensaje tal cual sale (lo tienes capturado del ensayo) | "Marta sigue siendo Contributor. No le he quitado ningún rol. Simplemente no está en la lista." |
| 5 | **Marta** · pestaña 2 (`FS-Ecommerce-Sandbox`) | **+ New item** → **Notebook** → nombre `nb_ofertas_navidad` → **Create** | Se abre el notebook nuevo | "Misma persona, misma capacidad, otro workspace. La regla R0 hace su trabajo." |
| 6 | **David** · pestaña 1 (`FS-Ventas-Prod`) | **+ New item** → **Lakehouse** → nombre `lh_ventas_diciembre` → **Create** | Se crea el lakehouse | "David está en Ingeniería de Datos: lakehouse en producción, permitido." |
| 7 | **David** · misma pestaña | Vuelve al workspace → **+ New item** → **Eventhouse** | **Bloqueado** | "Ni siquiera el ingeniero. El Eventhouse no está en la lista de tipos. Si mañana Ventas necesita Real-Time, es una conversación y una línea en una regla, no un descubrimiento en la factura." |

> ⚠️ **No uses items de Power BI** (informes, modelos semánticos) en esta demo. La creación de items de Power BI todavía no pasaba por la política en la preview. Si sigue así cuando ensayes, añádelo en el paso 7: *"Y ojo: hoy los informes y modelos de Power BI todavía no pasan por esta política."*

**Si algo falla**
- Si Marta **puede** crear el notebook en Ventas-Prod (paso 4), la política no se ha aplicado. No insistas: *"Tarda hasta 15 minutos en propagarse; os lo enseño grabado"* → `clip1-item-creation.mp4`.
- Si la UI se cuelga: en la terminal, `python ensayar.py --demo 1 --pausa`. Ejecuta cada paso por API con la identidad de cada persona y muestra el resultado y el mensaje de Fabric.

**Después de la demo (no en directo)**
- Borra `nb_ofertas_navidad` y `lh_ventas_diciembre`, o ejecuta `python ensayar.py --demo 1`, que limpia al terminar. Los items creados a mano no los borra: hazlo desde el workspace.

---

## Demo 2 — Qué ajustes de workspace se pueden tocar

**Objetivo:** Marta sigue administrando su workspace, pero ya no puede tocar los dos ajustes que abren una vía de salida de datos.

**Estado de partida**
- `ps_fs_tenant` **activo** en el tenant. La política *Workspace settings editing* está en **Advanced**:
  - `W0-resto-de-ajustes`: Ajuste *Is none of* Encryption, OutboundNetworking
  - `W1-plataforma-seguridad`: Grupo *Is any of* `sg-fs-plataforma` **Y** Ajuste *Is any of* Encryption, OutboundNetworking
- Marta es Admin de `FS-Ecommerce-Sandbox`.
- El sandbox tiene la protección de red de salida **desactivada** (estado de partida, lo restaura `ensayar.py`).

**Paso a paso**

| # | Ventana | Qué haces | Qué se ve | Qué dices |
|---|---|---|---|---|
| 1 | Nuria · pestaña 2 (`ps_fs_tenant`) | Abre **Workspace settings editing** → modo **Advanced** → despliega **W0** y **W1** | Mismo patrón que la demo 1 | "Mismo patrón que antes. W0 primero, la que deja todo igual. Después W1, la que restringe. Si un día escribes solo W1, has bloqueado a todos los admins de workspace del tenant en cualquier ajuste gobernado." |
| 2 | **Marta** · pestaña 3 (ajustes del sandbox) | **General** → cambia la descripción a `Sandbox de e-commerce · campaña de Navidad` → **Save** | Se guarda | "Marta sigue siendo admin y puede tocar sus ajustes." |
| 3 | **Marta** · misma pestaña | **Network security** (o *Outbound networking*, según la preview) → activa **Block outbound public access** (protección de red de salida) → **Save** | **Bloqueado** | "Marta sigue siendo admin de su workspace. Solo ha perdido los dos interruptores que pueden abrir una vía de salida de datos." |

**Si algo falla:** si el paso 3 se permite, **desactiva la protección de inmediato** (si no, el sandbox se queda con la salida bloqueada) y pon `clip2-workspace-settings.mp4`. Si vas tarde, salta la demo y deja solo la slide 13 (−1'15").

**Después de la demo:** devuelve la descripción original. `python ensayar.py --demo 2` restaura la descripción y la red de salida que modifica el propio ensayo; el cambio manual del paso 2 tienes que deshacerlo a mano.

---

## Demo 3 — Con quién se comparten datos fuera (External data sharing)

**Objetivo:** misma persona y mismo workspace. Lo que decide si los datos salen es la etiqueta y el dominio de destino.

**Antes de empezar, dilo:** *"Esta política gobierna la compartición externa de datos de Fabric, la que comparte tablas de un lakehouse con otro tenant sin copiarlas. No gobierna compartir un informe de Power BI con un invitado."*

**Estado de partida**
- `ps_fs_tenant` activo. La política *External data sharing* está en **Advanced** con `E1-marketing-a-agencia`: Grupo *Is any of* `sg-fs-marketing-partners` **Y** Workspace *Is any of* `FS-Marketing-Prod` **Y** Etiqueta *Is any of* **General** **Y** Dominio *Is any of* `@<dominio de la agencia>`.
- Laura: Member de `FS-Marketing-Prod` y en `sg-fs-marketing-partners`.
- `LH_Campanas_Marketing` (etiqueta **General**, tabla `campanas_resultados`, 150 filas) y `LH_Clientes_Fidelizacion` (etiqueta **Confidencial**, tabla `clientes_fidelizacion`, 500 filas).
- **Ninguna compartición externa abierta** en esos lakehouses (las revoca `ensayar.py`).

**Paso a paso**

| # | Ventana | Qué haces | Qué se ve | Qué dices |
|---|---|---|---|---|
| 1 | Nuria · pestaña 2 | Abre **External data sharing** → **Advanced** → despliega **E1** | Cuatro condiciones | "Cuatro condiciones con Y: quién, desde dónde, qué etiqueta y a qué dominio. Aquí el valor por defecto es bloquear todo, así que esta regla solo puede abrir puertas, nunca cerrarlas por accidente." |
| 2 | Nuria | Señala la condición de **etiqueta** | *Is any of* General | "Fíjate en un detalle: *Is any of General* también bloquea lo que no tiene etiqueta. Si no está etiquetado, no sale. Es la mejor campaña de etiquetado que vas a hacer este año." |
| 3 | **Laura** · `FS-Marketing-Prod` | En la lista del workspace, **…** junto a `LH_Campanas_Marketing` → **External data share** → selecciona la tabla `campanas_resultados` → **Save and continue** → destinatario `laura.agencia@<dominio agencia>` → **Send** | Se crea la compartición (aparece el enlace o el diálogo de confirmación) | "General, desde Marketing y hacia la agencia: permitido." |
| 4 | **Laura** · mismo workspace | **…** junto a `LH_Clientes_Fidelizacion` → **External data share** → tabla `clientes_fidelizacion` → mismo destinatario → **Send** | **Bloqueado** | "Misma persona, mismo workspace, misma agencia. Lo que cambia es la etiqueta. La pone Purview, y quien decide es Fabric." |
| 5 | **Laura** | Repite el paso 3 con `LH_Campanas_Marketing`, pero hacia `laura.agencia@gmail.com` | **Bloqueado** | "Y ni siquiera lo que es General sale hacia un dominio que no está en la lista." |

**Si algo falla**
- **La política no aparece en el editor o E1 se rechazó al desplegar** (el despliegue lo avisa: `reglas no aplicadas: E1`): aplica el **plan B**. Enseña la regla en JSON (`politicas/ps_fs_tenant.json` en VS Code), pon `clip3-external-sharing.mp4` si lo grabaste y dilo en voz alta: *"Esta llega en las próximas semanas; así es como funcionará."*
- **El paso 3 falla con un error que no es de política** (el destinatario no existe): el tenant de la agencia está mal en `.env` (`FS_AGENCIA_DOMINIO`). Sigue con los pasos 4 y 5, que demuestran el bloqueo igualmente.

**Después de la demo:** revoca la compartición del paso 3 (lakehouse → **Manage external data shares** → **Revoke**), o ejecuta `python ensayar.py --demo 3`.

---

## Demo 4 — Gobierno como código y auditoría

**Objetivo:** una política se revisa como código, se activa por una persona con nombre y deja rastro.

**Estado de partida**
- `FS-Gobierno` conectado al repo `frasohome-gobierno-fabric` (rama `main`, carpeta `/fabric`), con los dos policy sets ya en Git.
- PR **abierto y sin fusionar**: "Añadir la agencia de Oporto a E1" (rama `demo/agencia-porto`), con un diff de una línea en `ps_fs_tenant.PolicySet/policySet.json`.
- Búsqueda de auditoría guardada en Purview con los eventos del ensayo de la víspera.

**Paso a paso**

| # | Ventana | Qué haces | Qué se ve | Qué dices |
|---|---|---|---|---|
| 1 | Navegador personal · pestaña PR | Abre el PR → pestaña **Files changed** | El diff: `+ "@agenciaporto.onmicrosoft.com"` debajo del dominio de la agencia actual | "Esto es una revisión de código de una política de gobierno. Hay autor, revisor, motivo y diff. Pregúntate cuándo fue la última vez que viste algo así para un cambio en un tenant setting." |
| 2 | Misma pestaña | Señala el texto del PR: *"fusionar este PR no cambia nada en Fabric"*. **No fusiones** | — | "**El merge no cambia nada.** Después hay que sincronizar el workspace, y la activación no se puede hacer desde Git: siempre hay una persona con nombre, una administradora de Fabric o de capacidad, que pulsa Activar. Para mí no es una limitación: es el control." |
| 3 | **Nuria** · pestaña 3 (Policies center) | Muestra los dos ámbitos: **Tenant** → `ps_fs_tenant` activo y **Capacidad FS-PROD** → `ps_fs_capacidad_prod` activo | La vista de gobierno con el estado de cada ámbito | "Desde aquí ve el tenant entero quien tiene que verlo. Un administrador de capacidad solo ve sus capacidades." |
| 4 | Navegador personal · pestaña Auditoría | Búsqueda guardada (**Audit** → **Search**): fechas de la víspera a hoy, usuario `marta.r@<tu dominio>`, actividades de Fabric. Abre el evento de **creación de notebook bloqueada** en `FS-Ventas-Prod` → panel de detalle | Usuario, workspace, operación y resultado | "No hay modo simulación. Tu simulación es esto: una capacidad de pruebas, un usuario dentro del grupo, otro fuera y el audit log. Cada evaluación, permitida o bloqueada, queda registrada." |

> En el ensayo, apunta el **nombre exacto de la operación** que registra Fabric al evaluar una política: no está documentado. Guárdalo como filtro en la búsqueda.

**Si algo falla**
- Si GitHub o Purview no cargan: usa las slides ocultas **15b** (PR) y **15c** (audit log), con las capturas del ensayo.
- **No actives nada en directo.**

**Después de la demo:** nada. El PR se queda abierto para la próxima vez. Si lo fusionas por error, `desplegar.py` te avisará; revierte el commit en `main` y sincroniza `FS-Gobierno`.

---

## Después del evento

1. `python desactivar.py`: desactiva los dos policy sets para no dejar el tenant restringido. No borra nada.
2. Si vas a reutilizar la demo: `python desplegar.py --solo activar` y, 15 minutos después, `python ensayar.py`.

## Chuleta (para tener impresa)

| Min | Pantalla | Acción | Resultado |
|---|---|---|---|
| 06:00 | Nuria | Item creation → R1 → **R0** | "La regla más importante" |
| 07:00 | Marta · Ventas-Prod | Notebook | ❌ |
| 07:45 | Marta · Sandbox | Notebook | ✅ |
| 08:15 | David · Ventas-Prod | Lakehouse | ✅ |
| 08:45 | David · Ventas-Prod | Eventhouse | ❌ |
| 09:30 | Nuria | Workspace settings → W0, W1 | — |
| 10:00 | Marta · ajustes del sandbox | Descripción | ✅ |
| 10:20 | Marta · ajustes del sandbox | Red de salida | ❌ |
| 10:45 | Nuria | External data sharing → E1 → etiqueta | — |
| 11:45 | Laura | Campañas (General) → agencia | ✅ |
| 12:30 | Laura | Clientes (Confidencial) → agencia | ❌ |
| 13:00 | Laura | Campañas → gmail.com | ❌ |
| 13:30 | GitHub | PR → Files changed | "El merge no cambia nada" |
| 14:30 | Nuria | Policies center | — |
| 15:00 | Purview | Evento bloqueado de Marta | "Tu simulación es el audit log" |
