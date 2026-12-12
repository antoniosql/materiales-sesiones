# Las dos políticas de la demo y lo que cuenta cada escenario

Este documento explica **qué hace** cada uno de los dos policy sets de la demo de FraSoHome y **qué situación real** representa cada escenario para cada persona. No es un paso a paso: para montar el tenant tienes [`06_demos-montaje-interfaz.md`](../generado/06_demos-montaje-interfaz.md) o `desplegar.py`, y para ejecutar las demos en directo, [`04_demos-paso-a-paso.md`](../generado/04_demos-paso-a-paso.md).

## La idea de fondo: solo lo que está en la lista

Un *policy set* de Fabric es un item más de un workspace (aquí, `FS-Gobierno`) con un **ámbito**, que puede ser una capacidad o todo el tenant. Cuando se activa, cada política que contiene funciona como una **lista de permitidos**:

- Cada **regla** tiene efecto *Allow* y una o varias **condiciones** que deben cumplirse a la vez (Y lógico): *quién*, *dónde* y *qué*.
- Lo que no encaja en ninguna regla **se bloquea**, aunque la persona tenga el rol de workspace que antes se lo permitía.
- Las políticas **no quitan roles**: actúan como una capa por encima de los permisos de workspace. Un Contributor sigue siendo Contributor, pero solo puede hacer lo que la lista le deja.
- Solo puede haber **un set activo por ámbito**, y los cambios tardan **hasta 15 minutos** en aplicarse.

De ahí sale el patrón que se repite en toda la demo. En las políticas que gobiernan algo que hoy está abierto, la primera regla que se escribe es la **regla «resto»** (R0, W0), que deja todo como estaba fuera de lo que se quiere gobernar. Después viene la regla que restringe (R1, W1). Si se activa solo la restrictiva, se bloquea a todo el mundo en ese ámbito.

## Las personas

| Persona | Papel en FraSoHome | Grupo | Accesos relevantes |
|---|---|---|---|
| **Nuria S.** | Plataforma de datos. Escribe y activa las políticas | `sg-fs-plataforma` · Fabric Administrator | Admin de `FS-Gobierno` |
| **David L.** | Ingeniería de datos | `sg-fs-ingenieria-datos` | Contributor en `FS-Ventas-Prod` y `FS-Stock-Prod` |
| **Marta R.** | E-commerce | — | Contributor en `FS-Ventas-Prod` · Admin de `FS-Ecommerce-Sandbox` |
| **Laura C.** | Marketing | `sg-fs-marketing-partners` | Member de `FS-Marketing-Prod` |

---

## Política 1 · `ps_fs_capacidad_prod`: quién crea qué en producción

**Ámbito:** la capacidad de producción (`FS-PROD` en el guion). **Política:** *Item creation*.

### Qué ofrece

Controla **qué tipos de item puede crear cada grupo y en qué workspaces**, sin tocar los roles. Responde a un problema habitual: en producción, cualquier Contributor puede crear lakehouses, notebooks o eventhouses. Eso trae desorden y, sobre todo, consumo de capacidad que nadie ha planificado.

| Regla | Qué dice | Para qué está |
|---|---|---|
| **R0 · resto de la capacidad** | Fuera de `FS-Ventas-Prod` y `FS-Stock-Prod`, se permite crear cualquier item | Red de seguridad: el resto de workspaces de la capacidad (sandbox, marketing, gobierno…) siguen igual que antes de activar la política |
| **R1 · ingeniería de datos en producción** | En `FS-Ventas-Prod` y `FS-Stock-Prod`, solo `sg-fs-ingenieria-datos` crea, y solo Lakehouse, Notebook, Data pipeline y Warehouse | La regla de gobierno: en producción crea quien debe y solo los tipos de item acordados |

El resultado es un catálogo de tipos de item cerrado para producción. Ampliarlo, por ejemplo para añadir Real-Time, es una decisión explícita: una línea más en R1.

### Escenario · Demo 1 «Quién crea qué»

| Persona | Situación que representa | Qué pasa | Por qué |
|---|---|---|---|
| **Nuria** | La responsable de plataforma enseña la política: un item con ámbito, estado *Active* y las reglas R0 y R1 | — | Gobierno como un item más, versionable y revisable |
| **Marta** | Alguien de negocio con permisos de Contributor en producción que quiere prototipar un notebook *ahí mismo* | ❌ Bloqueada en `FS-Ventas-Prod` | Tiene el rol, pero no está en el grupo de R1 |
| **Marta** | La misma persona hace lo mismo en su sandbox | ✅ Permitido en `FS-Ecommerce-Sandbox` | R0 deja el resto de la capacidad como estaba: experimentar sigue siendo posible, pero en su sitio |
| **David** | El ingeniero de datos crea un lakehouse en producción, que es su trabajo | ✅ Permitido | Cumple las tres condiciones de R1: grupo, workspace y tipo |
| **David** | El mismo ingeniero intenta crear un Eventhouse | ❌ Bloqueado | El tipo no está en la lista. Ni siquiera el perfil técnico añade cargas nuevas a producción sin que se decida |

**Mensaje:** en producción no basta con tener permisos. Hay que estar en la lista, y la lista dice también *qué* se puede crear.

---

## Política 2 · `ps_fs_tenant`: ajustes sensibles y compartición externa

**Ámbito:** todo el tenant. Contiene **dos políticas** distintas, porque solo puede haber un set activo por ámbito.

### 2a · *Workspace settings editing*

#### Qué ofrece

Separa los **ajustes de workspace corrientes** (nombre, descripción, contactos…), que siguen en manos de cada admin de workspace, de los **ajustes de seguridad**, que se reservan a Plataforma. Los dos ajustes gobernados son los que pueden abrir o cambiar una vía de salida de los datos:

- **Encryption**: claves gestionadas por el cliente (CMK).
- **Outbound networking**: protección de red de salida.

| Regla | Qué dice | Para qué está |
|---|---|---|
| **W0 · resto de ajustes** | Cualquiera que ya pudiera editar ajustes sigue pudiendo, salvo cifrado y red de salida | Los admins de workspace no pierden autonomía en lo cotidiano |
| **W1 · plataforma y seguridad** | Cifrado y red de salida solo los cambia `sg-fs-plataforma` | Los dos interruptores críticos quedan centralizados |

#### Escenario · Demo 2 «Qué ajustes se pueden tocar»

| Persona   | Situación que representa                                                          | Qué pasa    | Por qué                                                                 |
| --------- | --------------------------------------------------------------------------------- | ----------- | ----------------------------------------------------------------------- |
| **Nuria** | Enseña W0 y W1: el mismo patrón «resto primero, restricción después» de la demo 1 | —           | El patrón se repite en cualquier política que gobierne algo hoy abierto |
| **Marta** | Admin de su sandbox que actualiza la descripción para la campaña de Navidad       | ✅ Permitido | W0: lo cotidiano sigue siendo suyo                                      |
| **Marta** | La misma admin intenta activar la protección de red de salida                     | ❌ Bloqueada | W1: es un ajuste de seguridad y solo lo cambia Plataforma               |

**Mensaje:** delegar la administración de workspaces no obliga a delegar la seguridad. Marta sigue siendo admin y solo pierde los dos interruptores que afectan a la salida de datos.

### 2b · *External data sharing*

#### Qué ofrece

Decide **quién puede compartir datos fuera del tenant, desde qué workspace y hacia qué dominios**. A diferencia de las otras dos, aquí el comportamiento por defecto con la política activa es **bloquear todo**, así que no hace falta regla «resto»: cada regla solo abre una puerta concreta y no puede cerrar nada por accidente.

| Regla | Qué dice | Para qué está |
|---|---|---|
| **E1 · marketing a la agencia** | Solo `sg-fs-marketing-partners`, solo desde `FS-Marketing-Prod` y solo hacia el dominio de la agencia aprobada | Una única vía de salida, explícita y auditable. Cada socio nuevo es una línea más en la lista de dominios, y esa línea la decide gobierno, no quien comparte |

#### Escenario · Demo 3 «Con quién se comparten datos fuera»

| Persona | Situación que representa | Qué pasa | Por qué |
|---|---|---|---|
| **Nuria** | Enseña E1 y señala la lista de dominios: hoy tiene uno | — | El destino se gobierna, no se deja a criterio de quien comparte |
| **Laura** | Marketing envía los resultados de campañas a la agencia con la que trabaja | ✅ Permitido | Cumple las tres condiciones: grupo, workspace y dominio |
| **Laura** | Por comodidad, intenta mandar los mismos datos a una cuenta de Gmail | ❌ Bloqueada | El dominio no está en la lista |
| **Laura** | Intenta compartir con la agencia de Oporto, que empezará a trabajar con FraSoHome el mes que viene | ❌ Bloqueada | Aún no está aprobada: lo estará cuando alguien añada su dominio a la lista |

**Mensaje:** misma persona, mismo workspace y mismos datos. Lo único que cambia es el destino, y el destino lo decide la lista.

> Esta política estaba anunciada como *coming soon* en la preview. Si el tenant no la acepta, la demo se cuenta enseñando la regla E1 en [`politicas/ps_fs_tenant.json`](politicas/ps_fs_tenant.json).

---

## Resumen

| Policy set | Ámbito | Política | Reglas | Pregunta que responde | Quién lo vive |
|---|---|---|---|---|---|
| `ps_fs_capacidad_prod` | Capacidad de producción | Item creation | R0, R1 | ¿Quién crea qué tipo de item, y dónde? | Marta (❌ prod / ✅ sandbox), David (✅ lakehouse / ❌ eventhouse) |
| `ps_fs_tenant` | Tenant | Workspace settings editing | W0, W1 | ¿Qué ajustes de workspace puede tocar cada admin? | Marta (✅ descripción / ❌ red de salida) |
| `ps_fs_tenant` | Tenant | External data sharing | E1 | ¿Quién comparte fuera, desde dónde y con quién? | Laura (✅ agencia / ❌ Gmail / ❌ agencia de Oporto) |

Las definiciones exactas de las reglas están en [`politicas/`](politicas/), con marcadores (`{{workspace:…}}`, `{{grupo:…}}`, `{{agencia:dominio}}`) que `desplegar.py` sustituye por los identificadores reales del tenant.
