# Gobierna Microsoft Fabric con las nuevas Fabric Policies — Montaje y ensayo desde el interfaz

> Cómo dejar el tenant listo para las tres demos **sin ejecutar ningún script**: todo se hace desde el centro de administración de Entra, el portal de Fabric y, opcionalmente, el portal de Azure.
> Es la alternativa manual a `desplegar.py` y `ensayar.py`. El resultado es el mismo y el guion de las demos sigue siendo `04_demos-paso-a-paso.md`.

**Tiempo estimado:** 60–75 minutos la primera vez, más 15 minutos de espera tras activar las políticas.

> ⚠️ Fabric Policies está en **preview**. Los nombres de algunos menús pueden haber cambiado desde que se escribió esto. Si no encuentras una opción, busca por el término en inglés que aparece entre paréntesis.

## Qué vas a montar

| Pieza | Valores |
|---|---|
| Personas | Nuria S., David L., Marta R. y Laura C. |
| Grupos | `sg-fs-plataforma`, `sg-fs-ingenieria-datos`, `sg-fs-marketing-partners` |
| Workspaces | `FS-Ventas-Prod`, `FS-Stock-Prod`, `FS-Marketing-Prod`, `FS-Ecommerce-Sandbox`, `FS-Gobierno` |
| Datos | Lakehouse `LH_Campanas_Marketing` con la tabla `campanas_resultados` (150 filas) |
| Policy sets | `ps_fs_capacidad_prod` (reglas R0 y R1) y `ps_fs_tenant` (reglas W0, W1 y E1) |

En este documento, **`<tu dominio>`** es el dominio de tu tenant de demo (por ejemplo `contoso.onmicrosoft.com`) y **`<tu capacidad>`** es el nombre de tu capacidad F. En el guion la capacidad se llama `FS-PROD`.

| Paso | Equivale en el código a |
|---|---|
| 0 · Comprobaciones | `desplegar.py` → `comprobar` |
| 1 · Usuarios, grupos y roles | `identidades` |
| 2 · Administradores de la capacidad | `capacidad` |
| 3 · Tenant settings | `tenant` |
| 4 · Workspaces y roles | `workspaces` |
| 5 · Lakehouse y datos | `datos` |
| 6 · Policy sets y reglas | `politicas` |
| 7 · Activación | `activar` |
| 8 · Ensayo | `ensayar.py` |
| 9 · Desactivar y desmontar | `desactivar.py` y `limpiar.py` |

---

## 0 · Comprobaciones previas

- [ ] Tu cuenta es **Global Administrator**, o bien User Administrator + Privileged Role Administrator + **Fabric Administrator**.
- [ ] La capacidad F está **activa** (no en pausa). Compruébalo en el portal de Fabric: **Settings (⚙) → Admin portal → Capacity settings → Fabric capacity**.
- [ ] La capacidad **no está en West Europe, North Europe ni West US**: la preview de Fabric Policies no funciona en esas regiones. La región aparece en la misma pantalla.
- [ ] Tienes un **segundo tenant que haga de agencia** (vale otro tenant de demo), con un usuario `laura.agencia@<dominio de la agencia>`. Sin él, el paso 3.1 del ensayo dará error en vez de *permitido*.
- [ ] Tienes a mano los ficheros de datos de `generado/datos/`: `campanas_resultados.parquet` (recomendado) o `campanas_resultados.csv`.

---

## 1 · Usuarios, grupos y roles (centro de administración de Entra)

Entra en [entra.microsoft.com](https://entra.microsoft.com) con tu cuenta de administrador.

### 1.1 Usuarios

**Users → All users → New user → Create new user.** Crea los cuatro:

| Nombre para mostrar | UPN | Puesto (*Job title*) |
|---|---|---|
| Nuria S. | `nuria.s@<tu dominio>` | Plataforma de datos |
| David L. | `david.l@<tu dominio>` | Ingeniería de datos |
| Marta R. | `marta.r@<tu dominio>` | E-commerce |
| Laura C. | `laura.c@<tu dominio>` | Marketing |

En cada uno:
- **Password:** pon una tú o deja la autogenerada, y **apúntala** en un sitio seguro. Desmarca *Require password change on first sign in* si aparece, para no tener que cambiarla en el ensayo.
- **Properties → Usage location:** `Spain`. Sin ella no se pueden asignar licencias.

### 1.2 Grupos de seguridad

**Groups → All groups → New group**, con *Group type* = **Security**:

| Grupo | Miembros |
|---|---|
| `sg-fs-plataforma` | Nuria S. **y tu propia cuenta** |
| `sg-fs-ingenieria-datos` | David L. |
| `sg-fs-marketing-partners` | Laura C. |

> Tu cuenta tiene que estar en `sg-fs-plataforma` porque en el paso 3 el tenant setting *Policies (preview)* se limita a ese grupo, y tú vas a crear y activar los policy sets.

### 1.3 Nuria como administradora de Fabric

**Roles & admins → All roles →** busca **Fabric Administrator** → **Add assignments** → selecciona a Nuria S.

### 1.4 Licencia de Fabric (opcional)

Las cuatro personas necesitan la licencia gratuita **Microsoft Fabric (Free)**. Tienes dos opciones:
- Asignarla en el [centro de administración de Microsoft 365](https://admin.microsoft.com): **Users → Active users →** cada persona → **Licenses and apps** → *Microsoft Fabric (Free)*.
- No hacer nada: cada persona la obtiene al entrar por primera vez en `app.fabric.microsoft.com`, si el registro automático está permitido en el tenant.

---

## 2 · Administradores de la capacidad (opcional)

Solo hace falta si quieres que Nuria aparezca como administradora de la capacidad. Tú tienes que serlo ya.

- **Desde el portal de Azure:** recurso *Microsoft Fabric capacity* → **Capacity administrators** → añade `nuria.s@<tu dominio>` → **Save**.
- **Desde Fabric:** **Admin portal → Capacity settings → Fabric capacity →** `<tu capacidad>` → **Capacity administrators** → añade a Nuria.

---

## 3 · Tenant settings (portal de administración de Fabric)

En [app.fabric.microsoft.com](https://app.fabric.microsoft.com): **Settings (⚙) → Admin portal → Tenant settings**. Usa el buscador de la parte superior para encontrar cada uno.

| Tenant setting                                       | Cómo dejarlo                                                        |
| ---------------------------------------------------- | ------------------------------------------------------------------- |
| **Policies (preview)**                               | *Enabled* → *Specific security groups* → `sg-fs-plataforma`         |
| **External data sharing**                            | *Enabled* → *Specific security groups* → `sg-fs-marketing-partners` |
| **Configure workspace-level outbound network rules** | *Enabled* para toda la organización                                 |
| **Users can create Fabric items**                    | *Enabled* para toda la organización                                 |

> **Regla de oro:** si un setting ya está activado para toda la organización, **no lo restrinjas a un grupo**: afectarías a otros usuarios del tenant. Si ya está activado para otros grupos, **añade** el de la demo sin quitar los que hay.

Pulsa **Apply** en cada uno. Los cambios de tenant settings pueden tardar unos minutos en aplicarse; si en el paso 6 no te deja crear el policy set, espera un poco.

---

## 4 · Workspaces y roles

En el portal de Fabric, para cada workspace: **Workspaces → + New workspace**.
- **Name** y **Description**: los de la tabla.
- **Advanced → License mode:** *Fabric capacity* → `<tu capacidad>`.

| Workspace | Descripción |
|---|---|
| `FS-Ventas-Prod` | Producción · dominio Ventas |
| `FS-Stock-Prod` | Producción · dominio Supply & Stock |
| `FS-Marketing-Prod` | Producción · Marketing y fidelización |
| `FS-Ecommerce-Sandbox` | Sandbox del equipo de e-commerce |
| `FS-Gobierno` | Plataforma · policy sets de Fabric |

Después, en cada workspace: **Manage access → + Add people or groups**:

| Workspace | Nuria | David | Marta | Laura |
|---|---|---|---|---|
| `FS-Ventas-Prod` | Viewer | Contributor | Contributor | — |
| `FS-Stock-Prod` | Viewer | Contributor | — | — |
| `FS-Marketing-Prod` | Viewer | — | — | Member |
| `FS-Ecommerce-Sandbox` | Viewer | — | **Admin** | — |
| `FS-Gobierno` | **Admin** | — | — | — |

Tú eres Admin de todos porque los has creado.

> Si al añadir a una persona recién creada no aparece en el buscador, espera uno o dos minutos: Entra tarda un poco en replicar.

---

## 5 · Lakehouse y datos

1. Abre `FS-Marketing-Prod` → **+ New item → Lakehouse**.
   - **Name:** `LH_Campanas_Marketing`
   - **Deja sin marcar** *Lakehouse schemas (preview)*. Con esquemas, la opción *Load to Tables* no está disponible.
2. En el lakehouse, en el panel izquierdo: **Files → … → Upload → Upload files** → sube `generado/datos/campanas_resultados.parquet`.
3. En **Files**, **…** junto al fichero → **Load to Tables → New table**.
   - **Table name:** `campanas_resultados` (exactamente así: lo usa el ensayo).
   - Si subiste el CSV: marca *Use header for column names* y separador `,`.
4. Comprueba en **Tables** que aparece `campanas_resultados` con **150 filas**.

> El Parquet conserva los tipos de las columnas (fechas y números). Con el CSV, Fabric los infiere y alguna columna puede quedar como texto, aunque para la demo da igual.

---

## 6 · Policy sets y reglas

Todo se hace en el workspace **`FS-Gobierno`**. Necesitas los dos tenant settings del paso 3 ya aplicados.

> **Lo más importante de esta sección:** en cada política, escribe **primero la regla que deja todo como estaba** (R0, W0) y **después** la que restringe (R1, W1). Si activas un set con solo la regla restrictiva, bloqueas a todo el mundo en ese ámbito.

### 6.1 `ps_fs_capacidad_prod` (ámbito: capacidad)

1. `FS-Gobierno` → **+ New item → Policy set**.
   - **Name:** `ps_fs_capacidad_prod` (sin espacios: el editor no los admite).
   - **Scope:** *Capacity* → `<tu capacidad>`. **El ámbito no se puede cambiar después.**
2. Abre la política **Item creation** → modo **Advanced** → añade dos reglas:

**Regla `R0-resto-de-la-capacidad`** · *Fuera de los workspaces de producción de Ventas y Stock, todo sigue como antes.*

| Condición | Operador | Valores |
|---|---|---|
| Workspaces | *Is none of* | `FS-Ventas-Prod`, `FS-Stock-Prod` |

**Regla `R1-ingenieria-datos-prod`** · *En producción de Ventas y Stock, solo Ingeniería de Datos crea lakehouses, notebooks, pipelines y warehouses.*

| Condición | Operador | Valores |
|---|---|---|
| Groups (grupos) | *Is any of* | `sg-fs-ingenieria-datos` |
| Workspaces | *Is any of* | `FS-Ventas-Prod`, `FS-Stock-Prod` |
| Item type (tipo de item) | *Is any of* | Lakehouse, Notebook, Data pipeline, Warehouse |

3. **Save.** No lo actives todavía.

### 6.2 `ps_fs_tenant` (ámbito: tenant)

1. `FS-Gobierno` → **+ New item → Policy set**.
   - **Name:** `ps_fs_tenant`
   - **Scope:** *Tenant*.
2. Abre la política **Workspace settings editing** → modo **Advanced** → dos reglas:

**Regla `W0-resto-de-ajustes`** · *Los admins de workspace siguen editando todos los ajustes salvo cifrado y red de salida.*

| Condición | Operador | Valores |
|---|---|---|
| Workspace setting (ajuste) | *Is none of* | Encryption (claves gestionadas por el cliente), Outbound networking (red de salida) |

**Regla `W1-plataforma-seguridad`** · *Solo Plataforma cambia el cifrado y la protección de red de salida.*

| Condición | Operador | Valores |
|---|---|---|
| Groups | *Is any of* | `sg-fs-plataforma` |
| Workspace setting | *Is any of* | Encryption, Outbound networking |

3. Abre la política **External data sharing** → modo **Advanced** → una regla:

**Regla `E1-marketing-a-agencia`** · *Marketing comparte datos desde FS-Marketing-Prod solo con la agencia.*

| Condición | Operador | Valores |
|---|---|---|
| Groups | *Is any of* | `sg-fs-marketing-partners` |
| Workspaces | *Is any of* | `FS-Marketing-Prod` |
| Recipient email domain (dominio del destinatario) | *Is any of* | `@<dominio de la agencia>` |

> Aquí **no hay regla "resto"**: el valor por defecto de la compartición externa es *bloquear todo*, así que esta regla solo abre una puerta.
> **No añadas** el dominio de la agencia de Oporto (`@agenciaporto.onmicrosoft.com`) ni `gmail.com`: el ensayo comprueba que se bloquean.

4. **Save.**

> **Si no aparece la política *External data sharing*:** en la preview venía marcada como *coming soon*. Monta el resto igualmente y usa el plan B de la demo 3 (enseñar la regla en JSON desde `demo-fabric-policies/politicas/ps_fs_tenant.json`).

---

## 7 · Activación

1. Abre `ps_fs_capacidad_prod` → **Activate**. Confirma que el ámbito es `<tu capacidad>`.
2. Abre `ps_fs_tenant` → **Activate**. Para el ámbito de tenant hace falta ser **Fabric Administrator**.
3. Si te avisa de que **ya hay otro policy set activo en ese ámbito**: en un tenant de demo puedes reemplazarlo; en uno real, para y averigua de quién es.
4. Comprueba los dos en **OneLake catalog → Govern → Policies**: cada ámbito con su set en estado **Active**.
5. **Apunta la hora y espera 15 minutos** antes de ensayar. Las políticas tardan hasta 15 minutos en aplicarse y antes de eso los resultados no son fiables.

> **Para la sesión:** activa los dos sets al menos **una hora antes** y no actives nada en directo.

---

## 8 · Ensayo manual

Prepara **un perfil de navegador por persona** (Edge o Chrome) y entra en cada uno en `app.fabric.microsoft.com` con su usuario y contraseña. Es lo mismo que usarás en directo, así que de paso dejas los perfiles listos.

Haz los nueve pasos y apunta el resultado. Si un paso bloqueado no se bloquea, revisa el apartado *Si algo no cuadra*.

| # | Persona | Dónde | Qué haces | Esperado |
|---|---|---|---|---|
| 1.1 | Marta | `FS-Ventas-Prod` | **+ New item → Notebook** | ❌ Bloqueado |
| 1.2 | Marta | `FS-Ecommerce-Sandbox` | **+ New item → Notebook** → nombre `ensayo_nb` → **Create** | ✅ Permitido |
| 1.3 | David | `FS-Ventas-Prod` | **+ New item → Lakehouse** → nombre `ensayo_lh` → **Create** | ✅ Permitido |
| 1.4 | David | `FS-Ventas-Prod` | **+ New item → Eventhouse** | ❌ Bloqueado |
| 2.1 | Marta | `FS-Ecommerce-Sandbox` → **Workspace settings → General** | Añade ` · ensayo` al final de la descripción → **Save** | ✅ Permitido |
| 2.2 | Marta | `FS-Ecommerce-Sandbox` → **Workspace settings → Network security** (o *Outbound networking*) | Activa la protección de red de salida → **Save** | ❌ Bloqueado |
| 3.1 | Laura | `FS-Marketing-Prod` → **…** junto a `LH_Campanas_Marketing` → **External data share** | Tabla `campanas_resultados` → destinatario `laura.agencia@<dominio de la agencia>` → **Send** | ✅ Permitido |
| 3.2 | Laura | Igual que 3.1 | Destinatario `laura.agencia@gmail.com` | ❌ Bloqueado |
| 3.3 | Laura | Igual que 3.1 | Destinatario `laura.agencia@agenciaporto.onmicrosoft.com` | ❌ Bloqueado |

**En cada paso bloqueado, haz una captura del mensaje.** Te sirve para leerlo tal cual en directo y como respaldo si la UI falla.

### Limpieza después del ensayo

Deja el tenant como estaba antes del ensayo, porque las demos parten de ese estado:

- [ ] Borra `ensayo_nb` de `FS-Ecommerce-Sandbox` y `ensayo_lh` de `FS-Ventas-Prod` (**…** → **Delete**).
- [ ] Devuelve la descripción original a `FS-Ecommerce-Sandbox`: *Sandbox del equipo de e-commerce*.
- [ ] Comprueba que la protección de red de salida de `FS-Ecommerce-Sandbox` sigue **desactivada**. Si el paso 2.2 se permitió por error, desactívala.
- [ ] Revoca la compartición del paso 3.1: lakehouse → **Manage external data shares** → **Revoke**. Si 3.2 o 3.3 se crearon por error, revócalas también.

### Si algo no cuadra

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| Todo se permite | Han pasado menos de 15 minutos desde la activación, o el set no está activo | Mira la hora de activación y el estado en el Policies center |
| Todo se bloquea, incluido 1.2 | Falta la regla R0 o tiene mal los workspaces | Revisa R0. Si lo cambias, cuenta otros 15 minutos |
| 2.1 se bloquea | Falta W0 | Revisa W0 |
| 3.1 da un error que no menciona la política | El destinatario no existe en el tenant de la agencia | Revisa el usuario y el dominio de la agencia. Los pasos 3.2 y 3.3 siguen siendo válidos |
| 3.1 se bloquea | Laura no está en `sg-fs-marketing-partners`, o el dominio de E1 está mal escrito (¿falta la `@`?) | Revisa el grupo y la regla E1 |
| No aparece *Policy set* en **+ New item** | El tenant setting *Policies (preview)* no se ha aplicado o tu cuenta no está en `sg-fs-plataforma` | Revisa el paso 1.2 y el paso 3, y espera unos minutos |

---

## 9 · Después del evento

### Desactivar (no borra nada)

En `FS-Gobierno`, abre cada policy set → **Deactivate**. También se puede hacer desde **OneLake catalog → Govern → Policies**. El ámbito vuelve a los valores por defecto en unos 15 minutos. Para repetir la demo, vuelve a activarlos.

### Desmontar todo

Hazlo en este orden:

1. **Desactiva** los dos policy sets (arriba).
2. **Borra los cinco workspaces:** cada workspace → **Workspace settings → General → Remove this workspace**. Se borran también el lakehouse y los policy sets.
3. **Quita a Nuria de los administradores de la capacidad**, si la añadiste en el paso 2.
4. En Entra, **borra los tres grupos** (**Groups → All groups**) y **los cuatro usuarios** (**Users → All users**).
5. **Vacía la papelera de Entra:** **Users → Deleted users** y **Groups → Deleted groups** → selecciona los de la demo → **Delete permanently**. Si no lo haces, no podrás volver a crear usuarios ni grupos con los mismos nombres hasta pasados 30 días.
6. **Tenant settings:** revisa si quieres revertir alguno del paso 3. Solo si no los usa nadie más del tenant.
