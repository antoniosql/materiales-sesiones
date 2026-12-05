# Gobierna Microsoft Fabric con las nuevas Fabric Policies — Slides

> Contenido de cada slide y lo que se dice en ella. Sale del guion (`02_guion-sesion.md`); el paso a paso de las demos está en `04_demos-paso-a-paso.md`.
> La presentación se genera a partir de este fichero con la plantilla oficial `entrada/plantilla/Plantilla_Speakers_CPDP_2026.pptx`.

| | |
|---|---|
| Sesión | Christmas Power Data Platform 2026 · online · 20 minutos en directo |
| Ponente | Antonio José Soto Rodríguez |
| Tesis | **"Lo que no está en la lista, no pasa."** |
| Slides | 23 en total: 7 de la plantilla (portada, patrocinadores ×2, título, ponente, preguntas y gracias) + agenda + 15 de contenido, 2 de ellas ocultas como respaldo |
| Notas del orador | Cada slide lleva en las notas el texto literal que se dice |

## Mapa de la presentación

| # | Slide | Plantilla base | Min | Tipo |
|---|---|---|---|---|
| 1 | Portada del evento | Slide 1 de la plantilla | — | Plantilla |
| 2 | Patrocinadores | Slide 2 | — | Plantilla |
| 3 | Título de la sesión | Slide 3 | 00:00 | Plantilla rellenada |
| 4 | Conoce al ponente | Slide 4 | 00:20 | Plantilla rellenada |
| 5 | Agenda | Slide 6 | 00:40 | Plantilla rellenada |
| 6 | La lista de Papá Noel | Lienzo (slide 7) | 00:45 | Frase |
| 7 | FraSoHome: tres escenas | Contenido | 01:00 | Tarjetas |
| 8 | Antes: tres interruptores | Contenido | 02:15 | Tabla |
| 9 | Anatomía de una política | Contenido | 03:00 | Diagrama |
| 10 | Cómo se evalúa | Contenido | 04:00 | Flujo |
| 11 | Lo que NO hacen | Contenido | 05:00 | Tarjetas |
| 12 | Demo 1 · Item creation | Separador (slide 3) | 06:00 | Separador |
| 13 | Demo 2 · Workspace settings | Separador | 09:30 | Separador |
| 14 | Demo 3 · External data sharing | Separador | 10:45 | Separador |
| 15 | Demo 4 · Gobierno como código | Separador | 13:30 | Separador |
| 15b | *(oculta)* Captura del PR | Contenido | — | Respaldo |
| 15c | *(oculta)* Captura del audit log | Contenido | — | Respaldo |
| 16 | Siete trampas | Contenido | 15:45 | Rejilla |
| 17 | La checklist | Contenido | 17:15 | Pasos |
| 18 | Lo que no está en la lista, no pasa | Lienzo | 18:15 | Frase + QR |
| 19 | Preguntas | Slide 9 | 19:30 | Plantilla |
| 20 | Patrocinadores | Slide 10 | — | Plantilla |
| 21 | ¡Gracias! | Slide 11 | — | Plantilla |

---

## 1 · Portada del evento
Sin cambios. Está en pantalla mientras el moderador te presenta.

## 2 · Patrocinadores
Sin cambios. Pásala sin comentarla, o di una frase de agradecimiento si el moderador no lo ha hecho.

## 3 · Título de la sesión

**En pantalla**
- Antetítulo: CHRISTMAS POWER DATA PLATFORM
- Título: **Gobierna Microsoft Fabric con las nuevas Fabric Policies**
- Ponente: Antonio José Soto Rodríguez

**Notas**
> "Buenas tardes. Antes de nada, gracias por estar aquí: todo lo que se recauda en este maratón va a Cienciaterapia, que lleva ciencia y diversión a niños con cáncer. Si puedes, dona. Es lo más importante que vas a hacer en estos veinte minutos."

## 4 · Conoce al ponente

**En pantalla**
- Foto
- Antonio José Soto Rodríguez · Microsoft MVP · Fabric & Foundry
- Sobre mí: "Más de 25 años con datos en empresas. Doy clase en universidades y escuelas de negocio y escribo la newsletter Dataging. En todas mis demos aparece FraSoHome, una cadena de muebles y decoración que no existe pero tiene los problemas de todas."
- Redes: dataging.com · LinkedIn: Antonio Soto

**Notas**
> "Soy Antonio Soto, MVP de Microsoft en Fabric y Foundry, y llevo más de veinticinco años con datos en empresas."

## 5 · Agenda

**En pantalla**
1. El problema: interruptores de todo o nada
2. Cómo funcionan las Fabric Policies
3. Cuatro demos con FraSoHome
4. Antes de activarlas

**Notas**
> "Veinte minutos: el problema, cómo funcionan, cuatro demos y lo que tienes que saber antes de activarlas en tu tenant."

## 6 · La lista de Papá Noel

**En pantalla** (fondo claro, frase grande)
> **Papá Noel no tiene una lista negra.**
> **Tiene una lista de los que se han portado bien.**

**Notas**
> "Si no estás en la lista, no hay regalo. No hace falta que nadie te haya prohibido nada: simplemente no estás. Pues las nuevas Fabric Policies funcionan exactamente así. Y si no lo entiendes bien antes de activarlas, la mañana del 25 nadie en tu empresa va a poder crear un lakehouse."

## 7 · FraSoHome: tres escenas

**Título:** Tres escenas de cualquier tenant

**En pantalla**: tres tarjetas.

| Escena | Pregunta | Qué pasa |
|---|---|---|
| 1 | **¿Quién ha creado este Eventhouse en producción?** | Un Contributor puede crear cualquier tipo de item. Nadie lo prohibió y ahora consume CU en producción. |
| 2 | **¿Por qué el admin del sandbox ha tocado la red?** | Ser admin de un workspace es todo o nada: si puedes cambiar la descripción, también puedes cambiar la seguridad. |
| 3 | **Marketing necesita compartir con la agencia** | El tenant setting de compartición externa es un interruptor. No distingue qué datos salen ni hacia qué dominio. |

Pie: FraSoHome · capacidad `FS-PROD` · workspaces de Ventas, Stock, Marketing y un sandbox de e-commerce.

**Notas**
> "FraSoHome es una cadena de muebles y decoración que uso en todas mis sesiones. Tiene tiendas, e-commerce y un programa de fidelización, y sus datos viven en Fabric. Tres escenas reales de cualquier tenant. Marta, de e-commerce, es Contributor en Ventas y ha creado un Eventhouse en producción. Nadie le prohibió nada. El admin del sandbox ha tocado la protección de red, porque ser admin es todo o nada. Y Marketing quiere compartir resultados con la agencia, pero el interruptor no distingue qué datos ni hacia dónde."

## 8 · Antes: tres interruptores

**Título:** Gobernar Fabric hasta ahora

**En pantalla**: tabla.

| Necesidad | Lo que había | El problema |
|---|---|---|
| Controlar qué se crea | Tenant settings por tipo de item | Por tipo, sí. Por workspace, persona y tipo a la vez, no |
| Proteger ajustes sensibles | Ser o no ser admin del workspace | Todo o nada |
| Compartir fuera | Tenant setting *External data sharing* | Por grupo, pero sin etiqueta, sin dominio y sin workspace |

Frase destacada: *Las Fabric Policies no sustituyen los interruptores: les añaden condiciones.*

**Notas**
> "Gobernar Fabric hasta ahora era una mezcla de interruptores, grupos de seguridad y buena fe. Las Fabric Policies no sustituyen los interruptores: les añaden condiciones."

## 9 · Anatomía de una política

**Título:** Un policy set es un item más

**En pantalla**: cajas anidadas.
- **Policy set**: item de Fabric que vive en un workspace
- **Ámbito**: Tenant o Capacidad (se elige al crearlo y no se cambia)
- **Tres políticas**:
  - Item creation · Capacidad · *por defecto: permitido*
  - Workspace settings editing · Tenant · *por defecto: permitido*
  - External data sharing · Tenant · *por defecto: bloqueado*
- **Modo**: Allowed · Blocked · **Advanced** → reglas → condiciones

**Notas**
> "Tres piezas. Un policy set es un item de Fabric, como un lakehouse o un notebook, que vive en un workspace. Al crearlo eliges el ámbito: el tenant entero o una capacidad. Y dentro configuras las políticas que admite ese ámbito: hoy son tres. Para cada una eliges permitir todo, bloquear todo o Advanced, que es donde escribes reglas. Fíjate en los valores por defecto: crear items y editar ajustes están permitidos por defecto, y compartir fuera está bloqueado. Volveremos a esto en las trampas."

## 10 · Cómo se evalúa

**Título:** Lo que no está en la lista, no pasa

**En pantalla**: flujo de izquierda a derecha.
`Acción del usuario` → `¿Policy set activo en el ámbito?` → `¿Hay reglas?` → **sí** → `¿Encaja en alguna regla?` → **PERMITIDO** / **BLOQUEADO** → audit log.
Si no hay reglas, se aplica el comportamiento por defecto.

Recuadro:
- Dentro de una regla, las condiciones se combinan con **Y**
- Entre reglas, con **O**
- Operadores: `Is any of` · `Is none of`
- El único efecto es **Allow**: no hay reglas de denegar
- Condiciones: grupo de Entra · workspace · etiqueta de Purview · tipo de item · ajuste del workspace · dominio del destinatario

**Notas**
> "La regla de oro: en cuanto hay una regla, lo que no encaja en ninguna se bloquea. Es una lista de permitidos. No hay 'deny'. Si quieres excluir algo, lo haces con 'Is none of'. Dentro de una regla, todas las condiciones tienen que cumplirse. Entre reglas, basta con una."

## 11 · Lo que NO hacen

**Título:** Tres cosas que no hacen

**En pantalla**: tres tarjetas.
1. **No conceden permisos.** Primero el rol de siempre; después decide la política.
2. **No se saltan los tenant settings.** Para crear un item tienen que permitirlo los dos.
3. **No sustituyen a OneLake security ni a Purview.** Purview etiqueta, OneLake security decide quién lee y la política decide qué puedes *hacer*.

**Notas**
> "Una política no te deja crear nada si no eres Contributor. No se salta un tenant setting: tienen que permitirlo los dos. Y no sustituye a nadie: Purview pone la etiqueta, OneLake security decide quién lee y las políticas deciden qué acciones se permiten. Tres capas, y no se pisan."

## 12 · Demo 1 — Quién crea qué en producción

**Separador**
- Antetítulo: DEMO 1 · ITEM CREATION · ÁMBITO: CAPACIDAD
- Título: Quién crea qué en producción
- Regla: *"En producción de Ventas y Stock, solo Ingeniería de Datos crea lakehouses, notebooks, pipelines y warehouses. En el resto de la capacidad, todo sigue igual."*

**Notas** → `04_demos-paso-a-paso.md`, demo 1. Frase clave: *"Esta es la regla más importante de la sesión. Sin R0, nadie crearía nada en ninguna parte de la capacidad."*

## 13 · Demo 2 — Qué ajustes se pueden tocar

**Separador**
- Antetítulo: DEMO 2 · WORKSPACE SETTINGS · ÁMBITO: TENANT
- Título: Qué ajustes de workspace se pueden tocar
- Regla: *"Solo Plataforma cambia la red de salida y las claves de cifrado. El resto de ajustes, como siempre."*

**Notas** → demo 2. Frase clave: *"Marta sigue siendo admin de su workspace. Solo ha perdido los dos interruptores que pueden abrir una vía de salida de datos."*

## 14 · Demo 3 — Con quién se comparten datos fuera

**Separador**
- Antetítulo: DEMO 3 · EXTERNAL DATA SHARING · ÁMBITO: TENANT
- Título: Con quién se comparten datos fuera
- Regla: *"Marketing comparte con la agencia, desde su workspace, solo datos etiquetados como General. Nada más sale del tenant."*

**Notas** → demo 3. Frase clave: *"Si no está etiquetado, no sale. Es la mejor campaña de etiquetado que vas a hacer este año."*

## 15 · Demo 4 — Una política es código

**Separador**
- Antetítulo: DEMO 4 · GIT + POLICIES CENTER + AUDIT LOG
- Título: Una política es código
- Tres pasos: **PR** → **merge** → **activación (humana)**

**Notas** → demo 4. Frase clave: *"El merge no cambia nada. Siempre hay una persona con nombre que pulsa Activar."*

## 15b · *(oculta)* Respaldo: el PR
Hueco para la captura del PR "Añadir la agencia de Oporto a E1" con su diff de una línea. **Pégala después del ensayo.**

## 15c · *(oculta)* Respaldo: el audit log
Hueco para la captura del evento bloqueado de Marta en Purview. **Pégala después del ensayo.**

## 16 · Siete trampas

**Título:** Siete trampas antes de activarlas

**En pantalla**: rejilla de 7.

| # | Trampa | Qué hacer |
|---|---|---|
| 1 | La primera regla le da la vuelta a todo | Escribe primero la regla que deja el resto igual (R0, W0) |
| 2 | No hay modo simulación | Capacidad de pruebas, un usuario dentro, otro fuera y el audit log |
| 3 | Hasta 15 minutos en aplicarse | Nunca actives en mitad de un cierre o de una demo |
| 4 | Un set activo por ámbito y ámbito fijo | Un set por ámbito, en un workspace de gobierno |
| 5 | Sin soporte en West Europe, North Europe y West US | Mira la región de tus capacidades |
| 6 | No conceden y no se saltan nada | Tenant setting y política tienen que permitirlo los dos |
| 7 | Es preview | Comprueba qué está activo en tu tenant |

**Notas**
> "La número cinco os va a doler. Muchísimos tenants españoles tienen sus capacidades en West Europe. Si es tu caso, hoy esto no te aplica, pero no esperes a que llegue para diseñar tus reglas. Y la número uno es la que más tenants va a romper: en cuanto escribes una regla, todo lo demás se bloquea."

## 17 · La checklist

**Título:** Cómo activarlas sin romper nada

**En pantalla**: 8 pasos numerados en dos columnas.
1. Revisa la región de tus capacidades
2. Activa *Policies (preview)* solo para el grupo de administración
3. Crea un workspace de gobierno conectado a Git
4. Empieza por la compartición externa: solo abre puertas
5. Después, creación de items en producción, con su R0
6. Ajustes de workspace, lo último
7. Documenta cada regla: en el JSON solo hay identificadores
8. PR → revisión → merge → activación con nombre → 15 min → audit log

Frase al pie: *Las políticas ejecutan decisiones. No las toman.*

**Notas**
> "Y antes de todo esto, un paso que ninguna herramienta da por ti: acordar qué es producción, quién es dueño de cada workspace y qué significa cada etiqueta. Las políticas ejecutan decisiones. No las toman."

## 18 · Lo que no está en la lista, no pasa

**En pantalla** (frase grande + QR de feedback)
> **Lo que no está en la lista, no pasa.**
> Asegúrate de que tu lista dice lo que tu organización ha decidido.

- QR: feedback de la sesión
- Cienciaterapia: *si esta sesión te ha ahorrado una tarde de sustos, esa tarde vale una donación*

**Notas**
> "Hoy hemos visto tres listas: quién crea qué en producción, quién toca los ajustes de seguridad y qué datos salen y hacia dónde. Las tres se escriben igual: primero la regla que deja todo como estaba y después la que restringe. Y las tres viven en Git, con un PR, una activación con nombre y un audit log. El patrón de reglas y la checklist están en el enlace del chat. Y otra vez: Cienciaterapia. Si esta sesión te ha ahorrado una tarde de sustos, esa tarde vale una donación. Feliz Navidad, y gracias."

## 19 · Preguntas
Sin cambios. Úsala en el colchón final si hay una pregunta en el chat. Las respuestas preparadas están en el guion.

## 20 · Patrocinadores
Sin cambios.

## 21 · ¡Gracias!
Sin cambios.
