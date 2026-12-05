# Gobierna Microsoft Fabric con las nuevas Fabric Policies — Demos paso a paso

> Cómo preparar y ejecutar las tres demos. El contexto de cada una está en `03_slides.md` y la escaleta completa en `02_guion-sesion.md`.
> El tenant se monta con el código de `2026\demo-fabric-policies` (`desplegar.py`, `ensayar.py`, `desactivar.py`).
> ¿Sin scripts? El montaje y el ensayo desde el interfaz gráfico están en `06_demos-montaje-interfaz.md`.

## Resumen

| Demo | Min | Persona en pantalla | Política | Ámbito | Policy set | Comprobación en `ensayar.py` |
|---|---|---|---|---|---|---|
| 1 · Quién crea qué | 06:00–10:00 (4') | Nuria → Marta → David | Item creation | Capacidad `FS-PROD` | `ps_fs_capacidad_prod` | 1.1 · 1.2 · 1.3 · 1.4 |
| 2 · Ajustes de workspace | 10:00–11:15 (1'15") | Nuria → Marta | Workspace settings editing | Tenant | `ps_fs_tenant` | 2.1 · 2.2 |
| 3 · Compartir fuera | 11:15–14:00 (2'45") | Nuria → Laura | External data sharing | Tenant | `ps_fs_tenant` | 3.1 · 3.2 · 3.3 |

**Regla de oro en directo: no se activa nada.** Los dos policy sets están activos desde al menos una hora antes. Cualquier activación tarda hasta 15 minutos y puede cambiar el resultado de las demos.

---

## Preparación

### Una semana antes

- [ ] `.env` con el **dominio real** del tenant de demo (`frasohome.onmicrosoft.com` no existe como tenant), la capacidad y el tenant de la agencia.
- [ ] `python desplegar.py` hasta que todo salga con `=`, y apunta los avisos.
- [ ] `python ensayar.py --login`: login de cada persona en una **ventana privada** (las contraseñas están en `.secrets/personas.json`).
- [ ] `python ensayar.py` con **los 9 pasos en OK**. Si algo sale FALLO o REVISAR, mira `.cache/ensayo-*.json`.
- [ ] Crea un **perfil de navegador por persona** (Edge o Chrome): *Nuria*, *David*, *Marta* y *Laura*, cada uno con su sesión iniciada en `app.fabric.microsoft.com`. Pon a cada perfil un color de tema distinto: así se ve en pantalla quién es quién.
- [ ] Graba los **clips de respaldo** (≤60 s cada uno, a 1080p) y guárdalos en local:
  - `clip1-item-creation.mp4`: pasos 4, 5 y 7 de la demo 1
  - `clip2-workspace-settings.mp4`: pasos 2 y 3 de la demo 2
  - `clip3-external-sharing.mp4`: pasos 3, 4 y 5 de la demo 3
- [ ] Haz **captura del mensaje de bloqueo** de cada paso bloqueado: es tu respaldo si la UI falla en directo.

### La víspera (10 dic)

- [ ] `python desplegar.py`: todo con `=`. Si cambia algo y se reactiva un set, espera 15 minutos.
- [ ] `python ensayar.py`: 9/9 OK.

### 1 hora antes

- [ ] `python desplegar.py --solo politicas --solo activar`: los dos sets en `= activo`.
- [ ] Cierra todo lo que no uses. Notificaciones de Windows, Teams y Outlook en silencio.
- [ ] Abre las pestañas en este orden (Ctrl+1…9 en cada ventana):

| Ventana / perfil | Pestaña | URL o ruta |
|---|---|---|
| Nuria | 1 · Policy set de capacidad | `FS-Gobierno` → `ps_fs_capacidad_prod` |
| Nuria | 2 · Policy set de tenant | `FS-Gobierno` → `ps_fs_tenant` |
| Marta | 1 · Producción de Ventas | workspace `FS-Ventas-Prod` |
| Marta | 2 · Sandbox | workspace `FS-Ecommerce-Sandbox` |
| Marta | 3 · Ajustes del sandbox | `FS-Ecommerce-Sandbox` → *Workspace settings* |
| David | 1 · Producción de Ventas | workspace `FS-Ventas-Prod` |
| Laura | 1 · Marketing | workspace `FS-Marketing-Prod` |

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

**Objetivo:** misma persona, mismo workspace y mismos datos. Lo que decide si salen es el dominio de destino, y la lista de dominios es una decisión de gobierno, no de quien comparte.

**Antes de empezar, dilo:** *"Esta política gobierna la compartición externa de datos de Fabric, la que comparte tablas de un lakehouse con otro tenant sin copiarlas. No gobierna compartir un informe de Power BI con un invitado."*

**Estado de partida**
- `ps_fs_tenant` activo. La política *External data sharing* está en **Advanced** con `E1-marketing-a-agencia`: Grupo *Is any of* `sg-fs-marketing-partners` **Y** Workspace *Is any of* `FS-Marketing-Prod` **Y** Dominio *Is any of* `@<dominio de la agencia>`.
- Laura: Member de `FS-Marketing-Prod` y en `sg-fs-marketing-partners`.
- `LH_Campanas_Marketing` (tabla `campanas_resultados`, 150 filas).
- **Ninguna compartición externa abierta** en el lakehouse (las revoca `ensayar.py`).

**Paso a paso**

| # | Ventana | Qué haces | Qué se ve | Qué dices |
|---|---|---|---|---|
| 1 | Nuria · pestaña 2 | Abre **External data sharing** → **Advanced** → despliega **E1** | Tres condiciones | "Tres condiciones con Y: quién, desde dónde y a qué dominio. Aquí el valor por defecto es bloquear todo, así que esta regla solo puede abrir puertas, nunca cerrarlas por accidente." |
| 2 | Nuria | Señala la condición de **dominio** | *Is any of* `@<dominio de la agencia>` | "Fíjate en esta lista. Hoy tiene un dominio. Cada socio nuevo es una línea más, y esa línea la decide gobierno, no quien comparte." |
| 3 | **Laura** · `FS-Marketing-Prod` | En la lista del workspace, **…** junto a `LH_Campanas_Marketing` → **External data share** → selecciona la tabla `campanas_resultados` → **Save and continue** → destinatario `laura.agencia@<dominio agencia>` → **Send** | Se crea la compartición (aparece el enlace o el diálogo de confirmación) | "Desde Marketing, alguien del grupo y hacia la agencia: permitido." |
| 4 | **Laura** · mismo workspace | Repite el paso 3, pero hacia `laura.agencia@gmail.com` | **Bloqueado** | "Misma persona, mismo workspace, mismos datos. Lo que cambia es el destino, y ese dominio no está en la lista." |
| 5 | **Laura** | Repite el paso 3 hacia `laura.agencia@agenciaporto.onmicrosoft.com` | **Bloqueado** | "La agencia de Oporto empieza a trabajar con nosotros el mes que viene. Hoy, bloqueada: hasta que alguien la añada a la lista." |

**Si algo falla**
- **La política no aparece en el editor o E1 se rechazó al desplegar** (el despliegue lo avisa: `reglas no aplicadas: E1`): aplica el **plan B**. Enseña la regla en JSON (`politicas/ps_fs_tenant.json` en VS Code), pon `clip3-external-sharing.mp4` si lo grabaste y dilo en voz alta: *"Esta llega en las próximas semanas; así es como funcionará."*
- **El paso 3 falla con un error que no es de política** (el destinatario no existe): el tenant de la agencia está mal en `.env` (`FS_AGENCIA_DOMINIO`). Sigue con los pasos 4 y 5, que demuestran el bloqueo igualmente.

**Después de la demo:** revoca la compartición del paso 3 (lakehouse → **Manage external data shares** → **Revoke**), o ejecuta `python ensayar.py --demo 3`.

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
| 10:00 | Nuria | Workspace settings → W0, W1 | — |
| 10:30 | Marta · ajustes del sandbox | Descripción | ✅ |
| 10:50 | Marta · ajustes del sandbox | Red de salida | ❌ |
| 11:15 | Nuria | External data sharing → E1 → dominios | — |
| 12:15 | Laura | Campañas → agencia | ✅ |
| 13:00 | Laura | Campañas → gmail.com | ❌ |
| 13:30 | Laura | Campañas → agencia de Oporto | ❌ ("hasta que alguien la añada a la lista") |
| 14:00 | Slides | Siete trampas y checklist | — |
