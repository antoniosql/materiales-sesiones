# Gobierna Microsoft Fabric con las nuevas Fabric Policies — Guion

| | |
|---|---|
| Evento | Christmas Power Data Platform 2026 · online · maratón solidario de 24 h (11–12 dic 2026) a favor de Cienciaterapia |
| Formato | **20 minutos en directo**, sin Q&A reservado (las preguntas van al chat) |
| Idioma | Español |
| Nivel | 200–300 |
| Caso | **FraSoHome**: retail de hogar con tiendas, e-commerce y fidelización; tenant `frasohome.onmicrosoft.com` |
| Slides | 14 + 4 demos en vivo (con clip grabado de respaldo para cada una) |
| Franja | *Confirmar en Sessionize* |

## La tesis en una frase

> **"Lo que no está en la lista, no pasa."**

## Los tres mensajes que tienen que sobrevivir a la sesión

1. **Las Fabric Policies convierten interruptores de todo o nada en reglas con condiciones**: quién, dónde, qué tipo de item, qué etiqueta y a qué dominio.
2. **Funcionan como una lista de permitidos.** En cuanto escribes la primera regla, todo lo que no encaja queda bloqueado. Por eso la primera regla que se escribe es la que deja el resto como estaba.
3. **Una política es un item de Fabric: se versiona, se revisa en un PR y se audita.** Lo único que no pasa por Git es la activación, y eso es bueno.

## Escaleta

| Min | Bloque | Qué pasa | Demo |
|---|---|---|---|
| 00:00–01:00 | Apertura | La lista de Papá Noel | — |
| 01:00–03:00 | El problema | FraSoHome y sus interruptores | — |
| 03:00–06:00 | Cómo funcionan | Policy set, ámbitos, reglas y condiciones | — |
| 06:00–09:30 | Demo 1 | Quién crea qué en la capacidad de producción | **Item creation** |
| 09:30–10:45 | Demo 2 | Qué ajustes de workspace se pueden tocar | **Workspace settings** |
| 10:45–13:30 | Demo 3 | Con quién se comparten datos fuera | **External data sharing** |
| 13:30–15:45 | Demo 4 | Gobierno como código y auditoría | **Git + Policies center + audit log** |
| 15:45–18:15 | Antes de activarlas | Siete trampas y la checklist | — |
| 18:15–19:30 | Cierre | La frase final y los recursos | — |
| 19:30–20:00 | Colchón | Una pregunta del chat si hay tiempo | — |

**Puntos de control.** En el 06:00 tienes que estar abriendo el policy set de la demo 1. En el 13:30, en el repositorio Git. En el 15:45, en la slide de las trampas. Si llegas tarde a cualquiera de ellos, aplica los *Recortes* del final.

---

## Antes de salir en directo

- [ ] **Las dos políticas activadas al menos 1 hora antes.** Tardan hasta 15 minutos en aplicarse y en directo no se activa nada.
- [ ] **Ensayo completo de las demos 1–3 la víspera**, para que existan eventos de evaluación en el audit log. La búsqueda de auditoría de la demo 4 va **ya ejecutada y abierta en una pestaña**: los eventos pueden tardar en aparecer.
- [ ] **Un perfil de navegador por persona** (Nuria, David, Marta y Laura), con la sesión ya iniciada y el zoom al 125 %. No se cambia de usuario cerrando sesión en directo.
- [ ] Pestañas abiertas en el orden de la escaleta (ver *Preparación del tenant*).
- [ ] **Clips de respaldo** de ≤60 s por demo, en local y no en streaming.
- [ ] Revisar el *Anexo B — Por verificar*. Fabric Policies está en preview y algo puede haber cambiado desde que escribí esto.
- [ ] Enlace del repositorio o del handout listo para pegarlo en el chat.
- [ ] Notificaciones del sistema, Teams y Outlook silenciados.

---

## 00:00–01:00 · Apertura: la lista de Papá Noel

**Slide 1 — Título + logo de Cienciaterapia**

> "Buenas tardes. Antes de nada, gracias por estar aquí: todo lo que se recauda en este maratón va a Cienciaterapia, que lleva ciencia y diversión a niños con cáncer. Si puedes, dona. Es lo más importante que vas a hacer en estos veinte minutos."

> "Soy Antonio Soto, MVP de Microsoft en Fabric y Foundry, y llevo más de veinticinco años con datos en empresas."

**Slide 2 — Fondo oscuro, una sola frase:**

> **Papá Noel no tiene una lista negra. Tiene una lista de los que se han portado bien.**

> "Si no estás en la lista, no hay regalo. No hace falta que nadie te haya prohibido nada: simplemente no estás. Pues las nuevas Fabric Policies funcionan exactamente así. Y si no lo entiendes bien antes de activarlas, la mañana del 25 nadie en tu empresa va a poder crear un lakehouse."

---

## 01:00–03:00 · El problema: FraSoHome y sus interruptores

**Slide 3 — FraSoHome en una imagen:** una capacidad de producción (`FS-PROD`) con cuatro workspaces (Ventas, Stock, Marketing y un sandbox de e-commerce) y tres escenas.

> "FraSoHome es una cadena de muebles y decoración que uso en todas mis sesiones. Tiene tiendas, e-commerce y un programa de fidelización, y sus datos viven en Fabric. Tres escenas reales de cualquier tenant."

1. **"¿Quién ha creado este Eventhouse en producción?"** Marta, de e-commerce, es Contributor en el workspace de Ventas. Y un Contributor puede crear **cualquier tipo de item**. Nadie le prohibió nada, y ahora hay algo consumiendo CU en producción que nadie pidió.
2. **"¿Por qué el admin del sandbox ha tocado la protección de red?"** Ser admin de un workspace es todo o nada: si puedes cambiar la descripción, también puedes cambiar los ajustes de seguridad.
3. **"Marketing necesita compartir resultados de campañas con la agencia."** El tenant setting de compartición externa es un interruptor: o lo enciendes para un grupo, o no. No distingue *qué* datos salen ni *a qué* dominio.

**Slide 4 — "Antes": tres interruptores**

| Necesidad | Lo que había | El problema |
|---|---|---|
| Controlar qué se crea | Tenant settings por tipo de item (y delegación a capacidad) | Por tipo, sí; por workspace, persona y tipo a la vez, no |
| Proteger ajustes sensibles | Ser o no ser admin del workspace | Todo o nada |
| Compartición externa | Tenant setting *External data sharing* | Por grupo, pero sin etiqueta, sin dominio y sin workspace |

> "Gobernar Fabric hasta ahora era una mezcla de interruptores, grupos de seguridad y buena fe. Las Fabric Policies no sustituyen los interruptores: les añaden condiciones."

---

## 03:00–06:00 · Cómo funcionan

### Slide 5 — Anatomía (1')

Diagrama de cajas anidadas:

```
Policy set (item de Fabric, vive en un workspace)
 └─ Ámbito: Tenant  o  Capacidad   ← se elige al crearlo y no se cambia
     └─ Políticas disponibles para ese ámbito
         ├─ Allow item creation ............ Capacidad · por defecto: todo permitido
         ├─ Allow workspace settings editing  Tenant   · por defecto: todo permitido
         └─ Allow external data sharing .... Tenant   · por defecto: todo bloqueado
             └─ Modo: Allowed | Blocked | Advanced
                 └─ Reglas (solo en Advanced) → Condiciones
```

> "Tres piezas. Un policy set es un item de Fabric, como un lakehouse o un notebook, que vive en un workspace. Al crearlo eliges el ámbito: el tenant entero o una capacidad. Y dentro configuras las políticas que admite ese ámbito: hoy son tres. Para cada una eliges *permitir todo*, *bloquear todo* o *Advanced*, que es donde escribes reglas."

> "Fíjate en los valores por defecto: crear items y editar ajustes están permitidos por defecto, y compartir fuera está bloqueado. Volveremos a esto en las trampas."

### Slide 6 — Cómo se evalúa (1')

```
Acción del usuario → ¿Qué ámbito? → ¿Policy set activo? → ¿Reglas?
   sin reglas → comportamiento por defecto
   con reglas → ¿alguna regla encaja?  sí → PERMITIDO   no → BLOQUEADO
                                       → se registra en el audit log
```

Y en un recuadro:

- **Dentro de una regla, las condiciones se combinan con Y.**
- **Entre reglas, con O.**
- **Operadores:** `Is any of` / `Is none of`.
- **Una condición que no pones no restringe nada.**
- **El único efecto es *Allow*.** No hay reglas de denegar: para excluir se usa `Is none of`.

> "La regla de oro: en cuanto hay una regla, lo que no encaja en ninguna se bloquea. Es una lista de permitidos. No hay 'deny'. Si quieres excluir algo, lo haces con 'Is none of'."

**Condiciones disponibles (en la misma slide, pequeño):** grupos de seguridad de Entra · workspaces · etiquetas de sensibilidad de Purview (incluida "sin etiqueta") · tipo de item (creación) · ajuste del workspace (ajustes) · dominio del destinatario (compartición).

### Slide 7 — Lo que NO hacen (1')

1. **No conceden permisos.** Si no eres Contributor, una política no te deja crear nada. Primero se exige el permiso de siempre y después decide la política.
2. **No se saltan los tenant settings.** Para crear un item tienen que permitirlo **las dos cosas**: el tenant setting del tipo de item y la política.
3. **No sustituyen a OneLake security ni a Purview.** OneLake security decide qué datos ves. Purview etiqueta y protege. **La política decide qué puedes *hacer* en la plataforma.**

> "Purview pone la etiqueta. OneLake security decide quién lee. Las políticas deciden qué acciones se permiten. Tres capas, y no se pisan."

---

## 06:00–09:30 · Demo 1 — Quién crea qué en producción (Item creation)

**Slide 8 — Título de la demo + la regla en castellano:**

> *"En los workspaces de producción de Ventas y Stock, solo Ingeniería de Datos puede crear lakehouses, notebooks, pipelines y warehouses. En el resto de la capacidad, todo sigue igual."*

**Paso a paso**

| # | Quién / dónde | Qué haces | Qué dices |
|---|---|---|---|
| 1 | **Nuria S.** (admin de Fabric y de la capacidad) · workspace `FS-Gobierno` | Abrir el item `ps_fs_capacidad_prod` (tipo *Policy set*, ámbito: capacidad `FS-PROD`). Señalar el estado **Activo** | "Esto es un item más del workspace. Su ámbito es la capacidad de producción y está activo desde antes de empezar la sesión, porque tarda hasta quince minutos en aplicarse." |
| 2 | Misma pantalla | Abrir **Item creation → Advanced**. Mostrar la regla `R1-ingenieria-datos-prod`: Grupos *Is any of* `sg-fs-ingenieria-datos` · Workspaces *Is any of* `FS-Ventas-Prod`, `FS-Stock-Prod` · Tipo de item *Is any of* Lakehouse, Notebook, Data pipeline, Warehouse | "Tres condiciones unidas con Y: quién, dónde y qué. Las tres tienen que cumplirse." |
| 3 | Misma pantalla | Mostrar la regla `R0-resto-de-la-capacidad`: Workspaces *Is none of* `FS-Ventas-Prod`, `FS-Stock-Prod`. Nada más | **"Esta es la regla más importante de la sesión.** Sin ella, al activar R1, nadie podría crear nada en ningún workspace de la capacidad. Es la que deja todo lo demás como estaba. Por eso se llama R0: es la primera que escribo." |
| 4 | **Marta R.** (Contributor en `FS-Ventas-Prod`, no está en el grupo) · `FS-Ventas-Prod` | *New item → Notebook* | Bloqueado. Lee el mensaje en voz alta. "Marta sigue siendo Contributor. No le he quitado ningún rol. Simplemente no está en la lista." |
| 5 | **Marta R.** · `FS-Ecommerce-Sandbox` (misma capacidad) | *New item → Notebook* | Permitido. "Misma persona, misma capacidad, otro workspace. La regla R0 hace su trabajo." |
| 6 | **David L.** (en `sg-fs-ingenieria-datos`) · `FS-Ventas-Prod` | *New item → Lakehouse* | Permitido. |
| 7 | **David L.** · `FS-Ventas-Prod` | *New item → Eventhouse* | Bloqueado. "Ni siquiera el ingeniero. El Eventhouse no está en la lista de tipos. Si mañana Ventas necesita Real-Time, es una conversación y una línea en una regla, no un descubrimiento en la factura." |

> ⚠️ **No uses items de Power BI (informes, modelos semánticos) en esta demo.** En el anuncio de la preview, Microsoft indicaba que la creación de items de Power BI todavía no se aplicaba. Compruébalo en el *Anexo B*. Si sigue así, menciónalo en el paso 7: *"Y ojo: hoy los informes y modelos de Power BI todavía no pasan por esta política."*

**Respaldo:** clip 1 (60 s), con los pasos 4, 5 y 7.

---

## 09:30–10:45 · Demo 2 — Qué ajustes de workspace se pueden tocar

**Slide 9 — La regla en castellano:**

> *"Solo Plataforma puede cambiar la protección de red de salida y las claves de cifrado de un workspace. Todos los demás ajustes, los de siempre."*

| # | Quién / dónde | Qué haces | Qué dices |
|---|---|---|---|
| 1 | **Nuria S.** · `ps_fs_tenant` (ámbito: tenant) | Abrir **Workspace settings editing → Advanced**. Regla `W0-resto-de-ajustes`: Ajustes *Is none of* [Outbound access protection, Customer-managed keys]. Regla `W1-plataforma-seguridad`: Grupos *Is any of* `sg-fs-plataforma` · Ajustes *Is any of* [los mismos dos] | "Mismo patrón que antes. W0 primero, la que deja todo igual. Después W1, la que restringe. Si un día escribes solo W1, has bloqueado a todos los admins de workspace del tenant en cualquier ajuste." |
| 2 | **Marta R.** (admin de `FS-Ecommerce-Sandbox`) | *Workspace settings* → cambiar la descripción | Permitido. |
| 3 | Misma | Intentar activar *Outbound access protection* | Bloqueado. "Marta sigue siendo admin de su workspace. Solo ha perdido los dos interruptores que pueden abrir una vía de salida de datos." |

> Los nombres exactos de los ajustes gobernables hay que comprobarlos en el editor (*Anexo B*). Las fuentes públicas citan la protección de red de salida y las claves gestionadas por el cliente.

**Respaldo:** clip 2 (40 s). **Si vas tarde:** salta la demo y deja solo la slide 9 (−1').

---

## 10:45–13:30 · Demo 3 — Con quién se comparten datos fuera (External data sharing)

**Slide 10 — La regla en castellano:**

> *"Marketing puede compartir con la agencia, desde su workspace, solo datos etiquetados como General. Nada más sale del tenant."*

> "Una precisión antes de empezar: esta política gobierna la **compartición externa de datos de Fabric**, la que comparte tablas de un lakehouse con otro tenant sin copiarlas. No gobierna compartir un informe de Power BI con un invitado."

| # | Quién / dónde | Qué haces | Qué dices |
|---|---|---|---|
| 1 | **Nuria S.** · `ps_fs_tenant` | Abrir **External data sharing → Advanced**. Regla `E1-marketing-a-agencia`: Grupos *Is any of* `sg-fs-marketing-partners` · Workspaces *Is any of* `FS-Marketing-Prod` · Etiqueta *Is any of* **General** · Dominio del destinatario *Is any of* `@agenciabrisa.onmicrosoft.com` | "Cuatro condiciones con Y: quién, desde dónde, qué etiqueta y a qué dominio. Y aquí el valor por defecto es *bloquear todo*, así que esta regla solo puede abrir puertas, nunca cerrarlas por accidente." |
| 2 | Misma pantalla | Señalar la condición de etiqueta | "Fíjate en un detalle: *Is any of General* también bloquea lo que **no tiene etiqueta**. Si no está etiquetado, no sale. Es la mejor campaña de etiquetado que vas a hacer este año." |
| 3 | **Laura C.** (Marketing, en el grupo) · `FS-Marketing-Prod` · `LH_Campanas_Marketing` (etiqueta **General**) | *External data share* → tabla `campanas_resultados` → destinatario `laura.agencia@agenciabrisa.onmicrosoft.com` | Permitido: se crea la compartición. |
| 4 | **Laura C.** · `LH_Clientes_Fidelizacion` (etiqueta **Confidencial**) | El mismo flujo, al mismo destinatario | Bloqueado. "Misma persona, mismo workspace, misma agencia. Lo que cambia es la etiqueta. La pone Purview, y quien decide es Fabric." |
| 5 | **Laura C.** · `LH_Campanas_Marketing` | El mismo flujo, a `@gmail.com` | Bloqueado. "Y ni siquiera lo que es General sale hacia un dominio que no está en la lista." |

> ⚠️ **Plan B.** Cuando se anunció la preview (30 sep 2026), la política de compartición externa venía marcada como *coming soon*, aunque Learn ya la documentaba. Si en tu tenant todavía no aparece: enseña la regla en JSON (*Anexo A*) y el clip 3 si llegaste a grabarlo, y dilo claramente en directo: *"Esta llega en las próximas semanas; así es como funcionará."*

**Respaldo:** clip 3 (60 s), con los pasos 3, 4 y 5.

---

## 13:30–15:45 · Demo 4 — Gobierno como código y auditoría

**Slide 11 — "Una política es código":** tres iconos: **PR → merge → activación (humana)**.

| # | Dónde | Qué haces | Qué dices |
|---|---|---|---|
| 1 | Repo `frasohome-gobierno-fabric` (Azure DevOps o GitHub), conectado al workspace `FS-Gobierno` | Abrir la carpeta del policy set `ps_fs_tenant` y el **PR abierto** "Añadir la agencia de Oporto a E1": el diff añade `@agenciaporto.onmicrosoft.com` a la condición de dominio | "Esto es una revisión de código de una política de gobierno. Hay autor, revisor, motivo y diff. Pregúntate cuándo fue la última vez que viste algo así para un cambio en un tenant setting." |
| 2 | Mismo repo | Mostrar el PR ya aprobado y el workspace `FS-Gobierno` sincronizado (*Source control*), **sin activar** | "Y ahora lo importante: **el merge no cambia nada.** La activación no se puede hacer desde Git. Siempre hay una persona con nombre, una administradora de Fabric o de capacidad, que pulsa *Activar*. Para mí no es una limitación: es el control." |
| 3 | **OneLake catalog → Govern → Policies center** | Mostrar los dos ámbitos (tenant y capacidad `FS-PROD`), cuál está activo en cada uno y su estado | "Desde aquí ve el tenant entero quien tiene que verlo. Un administrador de capacidad solo ve sus capacidades." |
| 4 | **Portal de Purview → Auditoría** (búsqueda ya ejecutada) | Abrir un evento **bloqueado** del ensayo: el de Marta creando un notebook en `FS-Ventas-Prod`. Señalar el usuario, el workspace y el resultado | "No hay modo simulación. Tu simulación es esto: una capacidad de pruebas, un usuario dentro del grupo, otro fuera y el audit log. Cada evaluación, permitida o bloqueada, queda registrada." |

> No actives nada en directo: tarda hasta 15 minutos y puede cambiar los permisos de las demos anteriores.

**Respaldo:** capturas del PR y del evento de auditoría en las slides ocultas 11b y 11c.

---

## 15:45–18:15 · Antes de activarlas

### Slide 12 — Siete trampas (1,5')

| # | Trampa | Qué hacer |
|---|---|---|
| 1 | **La primera regla le da la vuelta a todo.** En creación de items y en ajustes, el valor por defecto es *permitir todo*; al pasar a *Advanced*, lo que no encaja se bloquea | Escribe primero la regla que deja el resto como estaba (R0, W0) |
| 2 | **No hay modo simulación** | Capacidad no productiva, un usuario dentro, otro fuera y el audit log |
| 3 | **Hasta 15 minutos** para que se aplique un cambio | Nunca actives en mitad de un cierre o de una demo |
| 4 | **Una sola política activa por ámbito.** El ámbito se fija al crearla. Aún no hay ámbitos de dominio ni de workspace | Un policy set por ámbito, en un workspace de gobierno dedicado |
| 5 | **Región.** La preview no está soportada en capacidades de **West Europe, North Europe ni West US** | Mira dónde están tus capacidades antes de diseñar nada |
| 6 | **No conceden y no se saltan nada.** Ni roles ni tenant settings | Para crear un item tienen que permitirlo el tenant setting *y* la política |
| 7 | **Es preview.** Los items de Power BI aún no se aplicaban en creación, y la compartición externa llegó después | Comprueba qué está activo en tu tenant |

> "La número cinco os va a doler. Muchísimos tenants españoles tienen sus capacidades en West Europe. Si es tu caso, hoy esto no te aplica, pero no esperes a que llegue para diseñar tus reglas."

### Slide 13 — La checklist (1')

1. **Revisa la región** de tus capacidades.
2. Activa el tenant setting **Policies (preview)** solo para el grupo de administración.
3. Crea un **workspace de gobierno** dedicado, con acceso restringido y **conectado a Git**.
4. **Empieza por la compartición externa:** su valor por defecto es bloquear, así que cada regla solo abre una puerta controlada.
5. Después, **creación de items en la capacidad de producción**, siempre con su regla R0.
6. **Ajustes de workspace, lo último:** su valor por defecto es permisivo y un error bloquea el trabajo diario de los admins.
7. **Documenta cada regla** (nombre, para quién, qué y dónde). En el JSON solo hay identificadores.
8. Proceso de cambio: **PR → revisión → merge → activación con nombre → 15 min → audit log.**

> "Y antes de todo esto, un paso que ninguna herramienta da por ti: acordar qué es producción, quién es dueño de cada workspace y qué significa cada etiqueta. Las políticas ejecutan decisiones. No las toman."

---

## 18:15–19:30 · Cierre

**Slide 14 — Fondo oscuro:**

> **Lo que no está en la lista, no pasa.**
> Asegúrate de que tu lista dice lo que tu organización ha decidido.

> "Hoy hemos visto tres listas: quién crea qué en producción, quién toca los ajustes de seguridad y qué datos salen y hacia dónde. Las tres se escriben igual: primero la regla que deja todo como estaba y después la que restringe. Y las tres viven en Git, con un PR, una activación con nombre y un audit log."

> "Tenéis el patrón de reglas y la checklist en el enlace del chat. Y otra vez: Cienciaterapia. Si esta sesión te ha ahorrado una tarde de sustos, esa tarde vale una donación. Feliz Navidad, y gracias."

---

## 19:30–20:00 · Colchón

Si sobra tiempo, contesta una pregunta del chat (*Respuestas preparadas*). Si no, cierra y contesta en el chat después.

---

## Respuestas preparadas (para el chat)

| Pregunta | Respuesta corta |
|---|---|
| *"¿Cuesta dinero o consume CU?"* | Va incluido en la licencia de Fabric y no consume unidades de capacidad. |
| *"¿Mi capacidad está en West Europe: no puedo usarlo?"* | Hoy no está soportado en West Europe, North Europe ni West US. Diseña y prueba en una capacidad de otra región. |
| *"¿Puedo aplicarlo por dominio?"* | Aún no: los ámbitos son tenant y capacidad. Los ámbitos de dominio y de workspace no están disponibles todavía. |
| *"¿Sustituye a los tenant settings?"* | No. En la creación de items tienen que permitirlo los dos. En la compartición externa, si no hay una política activa que la gestione, manda el tenant setting de siempre. |
| *"¿Y si me equivoco y bloqueo a todo el mundo?"* | Desactiva el policy set: el ámbito vuelve a los valores por defecto y el item sigue en el workspace. Cuenta con hasta 15 minutos. |
| *"¿Cuántas reglas puedo tener?"* | Hasta 100 por política de tenant y 50 por política de capacidad, con hasta 50 valores por condición. |
| *"¿Se puede automatizar?"* | Sí: hay API REST para crear y configurar, y Git/CI/CD para versionar y desplegar. La activación es un paso aparte. |
| *"¿Esto es lo mismo que DLP o las protection policies de Purview?"* | No. Purview etiqueta, detecta y restringe el acceso a datos sensibles. Fabric Policies decide qué acciones de plataforma se permiten, y puede usar las etiquetas de Purview como condición. |

---

## Preparación del tenant (FraSoHome)

| Elemento | Valor | Notas |
|---|---|---|
| Tenant | `frasohome.onmicrosoft.com` | El de siempre |
| Capacidad | `FS-PROD` (F2 o F4) | **En una región soportada**, no West/North Europe ni West US |
| Tenant settings | *Policies (preview)* activado para `sg-fs-plataforma`. *Microsoft Purview Information Protection* activado. Tipos de item de la demo 1 permitidos | |
| Etiquetas | **General** y **Confidencial**, publicadas a los usuarios de la demo | Se reutilizan del caso del Bizz Summit |
| Grupos | `sg-fs-plataforma` (Nuria), `sg-fs-ingenieria-datos` (David), `sg-fs-marketing-partners` (Laura) | |
| Personas | **Nuria S.** (admin de Fabric y de `FS-PROD`) · **David L.** (ingeniero de datos) · **Marta R.** (e-commerce: Contributor en `FS-Ventas-Prod` y Admin en `FS-Ecommerce-Sandbox`) · **Laura C.** (Marketing: Contributor en `FS-Marketing-Prod`) | Nuria, David y Marta vienen del escenario del Bizz Summit. Laura es nueva |
| Workspaces en `FS-PROD` | `FS-Ventas-Prod`, `FS-Stock-Prod`, `FS-Marketing-Prod`, `FS-Ecommerce-Sandbox`, `FS-Gobierno` | `FS-Gobierno` solo para Plataforma, conectado a Git |
| Items | `LH_Campanas_Marketing` (General, tabla `campanas_resultados`) y `LH_Clientes_Fidelizacion` (Confidencial), los dos en `FS-Marketing-Prod` | Datos del caso FraSoHome |
| Policy sets | `ps_fs_capacidad_prod` (ámbito: capacidad `FS-PROD`): item creation. `ps_fs_tenant` (ámbito: tenant): workspace settings + external data sharing | Nombres sin espacios: el editor no los admite |
| Destinatario externo | `@agenciabrisa.onmicrosoft.com` | Para que la agencia acepte de verdad hace falta un segundo tenant. En la demo basta con crear la compartición |
| Repo Git | `frasohome-gobierno-fabric`, con un PR abierto que añade `@agenciaporto.onmicrosoft.com` | |

**Orden de las pestañas:** slides · Nuria/`FS-Gobierno` · Marta/`FS-Ventas-Prod` · Marta/`FS-Ecommerce-Sandbox` · David/`FS-Ventas-Prod` · Marta/ajustes del sandbox · Laura/`FS-Marketing-Prod` · repo/PR · Policies center · búsqueda de auditoría.

> Si hace falta algún script para sembrar el tenant o llamar a la API, va en `C:\dev\christmas-power-data-platform\2026\`, no en este repositorio.

## Recortes si te pasas de tiempo

- **−1'15"**: la demo 2 se queda solo en la slide 9.
- **−1'**: en la demo 1, quitar el paso 6 (David crea el lakehouse) y dejar solo el bloqueo del Eventhouse.
- **−45"**: en la demo 4, quitar el Policies center (paso 3).
- **Nunca recortar:** la slide 2 (la lista), la regla R0 de la demo 1, el bloqueo por etiqueta de la demo 3, la trampa de la región y la frase final.

---

## Anexo A — El patrón de reglas (handout)

| Política | Regla | Condiciones | Para qué |
|---|---|---|---|
| Item creation (capacidad) | **R0 · resto de la capacidad** | Workspaces *Is none of* [producción] | Que nada cambie fuera de producción |
| Item creation (capacidad) | **R1 · ingeniería en producción** | Grupo *Is any of* [ingeniería] · Workspaces *Is any of* [producción] · Tipo *Is any of* [tipos aprobados] | Quién crea qué en producción |
| Workspace settings (tenant) | **W0 · resto de ajustes** | Ajustes *Is none of* [ajustes de seguridad] | Que los admins sigan trabajando |
| Workspace settings (tenant) | **W1 · plataforma** | Grupo *Is any of* [plataforma] · Ajustes *Is any of* [ajustes de seguridad] | Solo Plataforma toca la seguridad |
| External data sharing (tenant) | **E1 · socio aprobado** | Grupo · Workspace · Etiqueta *Is any of* [General] · Dominio *Is any of* [socio] | Qué sale, desde dónde y hacia quién |

**La regla E1 en JSON** (formato de la documentación de Learn; sustituye los identificadores por los de tu tenant):

```json
{
  "displayName": "E1-marketing-a-agencia",
  "description": "Marketing comparte datos etiquetados como General desde FS-Marketing-Prod con la agencia.",
  "policy": "ExternalDataSharing",
  "conditions": [
    { "type": "Dynamic", "targetProperty": "principal.groups.id",
      "predicate": { "operator": "AnyOf", "values": ["<id sg-fs-marketing-partners>"] } },
    { "type": "Dynamic", "targetProperty": "workspace.id",
      "predicate": { "operator": "AnyOf", "values": ["<id FS-Marketing-Prod>"] } },
    { "type": "Dynamic", "targetProperty": "item.sensitivityLabel.id",
      "predicate": { "operator": "AnyOf", "values": ["<id etiqueta General>"] } },
    { "type": "Dynamic", "targetProperty": "externalDataShareRecipient.emailDomain",
      "predicate": { "operator": "AnyOf", "values": ["@agenciabrisa.onmicrosoft.com"] } }
  ]
}
```

## Anexo B — Por verificar antes del 11 de diciembre

- [ ] **¿Aparece la política de compartición externa en el tenant?** Se anunció como *coming soon*. Si no aparece, se aplica el plan B de la demo 3.
- [ ] **¿Siguen sin aplicarse los items de Power BI** en la política de creación?
- [ ] **Compartición externa y tenant setting:** comprobar qué pasa con el tenant setting *External data sharing* desactivado y la política activa. Las fuentes difieren: Microsoft dice que puede permitirla *el tenant setting o la regla*, y otras fuentes dicen que la política lo sustituye.
- [ ] **Nombres exactos** de los ajustes gobernables en la política de ajustes de workspace.
- [ ] **Mensaje que ve el usuario** al quedar bloqueado en cada demo. Haz una captura en el ensayo y léelo tal cual en directo.
- [ ] **Cómo serializa Git un policy set** (ficheros y estructura), para preparar el diff del PR.
- [ ] Si **editar las reglas de un policy set ya activo** (por Git o desde el editor) exige volver a activarlo.
- [ ] **Nombre de las operaciones** de evaluación en el audit log y su latencia real.
- [ ] Que la **lista de regiones no soportadas** no haya cambiado.
- [ ] Que no haya un estado GA o nuevas políticas después de Ignite (17–20 nov).

## Fuentes

- [What are Microsoft Fabric policies (preview)?](https://learn.microsoft.com/en-us/fabric/governance/fabric-policies-overview) · [en GitHub](https://github.com/MicrosoftDocs/fabric-docs/blob/main/docs/governance/fabric-policies-overview.md)
- [Create and activate a Fabric policy](https://learn.microsoft.com/en-us/fabric/governance/fabric-policies-get-started)
- [Allow external data sharing policy](https://learn.microsoft.com/en-us/fabric/governance/fabric-policies-external-data-sharing)
- [Fabric Policies: Granular governance at scale (Preview)](https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-policies-granular-governance-at-scale-preview/5368144)
- [Fabric September 2026 Feature Summary](https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-september-2026-feature-summary/5325825)
- [Mar Lizana — Policies en Microsoft Fabric: algo más que un interruptor](https://www.marlizana.es/en/blog/policies-en-microsoft-fabric-algo-mas-que-un-interruptor/)
- [Hopton Analytics — scopes, rules and allow lists](https://www.hoptonanalytics.com/blog/microsoft-fabric-policies-explained-tenant-and-capacity-rules-allow-lists-and-what-to-set-up-first)
- [Solv Systems — Rule-Based Governance](https://solv-systems.com/resources/microsoft-fabric-policies)
- [Top 10 Announcements from FabCon Europe 2026](https://procuresql.com/blog/2026/10/05/top-10-announcements-from-fabcon-europe-2026/)
