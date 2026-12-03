# Demo 4 · Cuando el agente se tuerce y cuando Marta se va

**Controles** · 4'30" · Riesgo alto en el paso 1 (propagación) → **paso 1 grabado** · Plan B: capturas de la slide 40

Dos historias con los controles de siempre aplicados a un sujeto nuevo:

1. `fs-triage-devoluciones` se marca como comprometido y Entra deja de darle tokens, sin tocar el agente.
2. Se cierra el hueco de la demo 1: un workflow avisa cuando Marta cambia de departamento, y el Asistente de
   Devoluciones pasa a tener sponsors de verdad.

---

## Teoría

### Atributos de seguridad: los carriles, convertidos en política

Cada identidad de agente lleva el atributo de seguridad personalizado **`FraSoHome.Carril`**, con uno de cuatro
valores: `Playground`, `Equipo`, `Produccion` o `Enterprise`. Sirve para:

- **Escribir el acceso condicional contra el atributo**, no contra una lista de agentes. Un agente nuevo que nace con
  `Carril = Produccion` queda cubierto por CA-AG-01 desde el primer día.
- **Que nadie se lo cambie para saltarse una política.** Solo lo asignan quienes tienen *Attribute Assignment
  Administrator*. Ni el owner del agente ni un Global Administrator pueden por defecto.

Detalle en [conceptos §6](conceptos.md#6--atributos-de-seguridad-personalizados).

### Acceso condicional para agentes

Las políticas de agentes **solo pueden bloquear** (no hay nadie que resuelva una MFA), seleccionan agentes por
atributo o por blueprint y tienen una condición propia: el **riesgo del agente**. Se evalúan cuando el agente pide un
token, en el paso 3 del flujo de la [demo 3](demo-3-sin-secretos.md#el-flujo-de-token-en-tres-pasos).

**CA-AG-01** ([acceso.py](../src/agentid/acceso.py)):

| | |
|---|---|
| Agentes | Filtro `CustomSecurityAttribute.FraSoHome_Carril -eq "Produccion"` |
| Condición | Riesgo del agente: **alto** |
| Recursos | Todos |
| Control | **Bloquear** |
| Estado | Activa (`CA_AG_01_STATE=enabled`) |

**CA-AG-02** bloquea el acceso a Azure Storage a los agentes de `Playground`. Va en report-only: en los sign-in logs
se ve `reportOnlyNotApplied` para los de Producción y `reportOnlyFailure` para los de Playground.

### ID Protection para agentes

ID Protection detecta comportamiento anómalo de los agentes y les asigna un **nivel de riesgo**. El administrador
puede además **confirmar comprometido**, que sube el riesgo a alto al momento. Con CA-AG-01, el agente se queda fuera
en su siguiente petición de token. Para volver a dejarlo entrar hace falta una decisión explícita: **confirmar
seguro**. Ver [conceptos §8](conceptos.md#8--id-protection-para-agentes).

### Lifecycle Workflows: cuando el sponsor se mueve

Un **workflow de mover** se dispara cuando cambia un atributo del usuario (aquí, `department`). Agent ID añade tareas
para sponsors:

| Tarea | En LW-Mover-Sponsors |
|---|---|
| Avisar al manager del sponsor | ✅ con copia a Jorge P. |
| Avisar a los co-sponsors | ✅ |
| Transferir los sponsorships al manager | ❌ a propósito |

En un mover se **avisa, no se transfiere**: si se transfiere, el agente de tiendas acaba con la responsable de
e-commerce como sponsor. Transferir tiene sentido en un **leaver**. Ver [conceptos §9](conceptos.md#9--ciclo-de-vida).

### Sponsors: persona más grupo

Los sponsors pueden ser personas y **grupos de Microsoft 365 o dinámicos** (hasta 5). La persona da la cara; el grupo
hace que el sponsor sobreviva al siguiente cambio de organigrama.

---

## Preparación

Una vez, al montar el tenant:

```powershell
python -m agentid atributos   # conjunto FraSoHome, atributo Carril y sus cuatro valores
python -m agentid acceso      # CA-AG-01 (activa) y CA-AG-02 (report-only)
python -m agentid ciclo       # LW-Mover-Sponsors
```

Requisitos:

- Licencias: M365 E7, o Agent 365 + Entra ID P1 (o M365 E3). Sin ellas, `acceso` y `ciclo` avisan y siguen.
- Nuria con *Attribute Definition Administrator*, *Attribute Assignment Administrator*, *Conditional Access
  Administrator*, *Lifecycle Workflows Administrator* y *Security Operator*.
- Lucía y Jorge con buzón (reciben el correo del workflow).

### Grabar el clip del paso 1 (el martes)

La propagación del riesgo no cabe en directo. Con el reloj visible:

```powershell
python -m agentid demo4 comprometer   # confirmCompromised → riesgo alto
# esperar ~6 min
python -m agentid demo4 logs          # 🛑 Entra ha denegado el token del agente: … 53003
```

Graba también *Risky agents* con el riesgo **High** y el sign-in log con **Failure** y CA-AG-01 aplicada. Después:

```powershell
python -m agentid demo4 descartar     # confirmSafe: vuelve a funcionar en ~4 min
```

| Acción | Se nota en |
|---|---|
| `demo4 comprometer` → aparece en *Risky agents* | ~3 min |
| `demo4 comprometer` → bloqueo en el log | ~6 min |
| `demo4 descartar` → el agente vuelve a funcionar | ~4 min |
| `demo4 mover` → correo a Lucía y Jorge | ~1 min |

No hace falta reiniciar el contenedor: `ca-fs-triage` renueva el token cada 120 s.

### El día de la sesión

- `python -m agentid ensayo reiniciar` al menos 30 min antes: Marta vuelve a ser sponsor y `fs-triage-devoluciones`
  queda sin riesgo.
- Ventanas abiertas:
  - Entra → **Conditional Access** → **CA-AG-01**.
  - Entra → **ID Governance → Lifecycle Workflows → LW-Mover-Sponsors**.
  - Outlook web con el perfil de **Jorge P.** (o de Lucía M.).
  - Entra → **Agent ID** → *Asistente de Devoluciones FraSoHome* → **Sponsors**.

---

## Paso a paso

### 1 · El agente se tuerce (1'30", clip)

En directo, 20": **CA-AG-01**. Agentes con `Carril = Produccion`, riesgo alto, bloquear.

Luego el clip de 60":

1. Nuria abre *Risky agents* → `fs-triage-devoluciones` → **Confirm compromised**.
2. Riesgo: **High**.
3. El log stream de `ca-fs-triage` muestra el error al pedir el token: `AADSTS53003`, bloqueado por acceso
   condicional.
4. Sign-in logs: **Failure**, con CA-AG-01 aplicada.

> *«Nadie ha tocado el agente, ni su código, ni su contenedor. Se ha quedado fuera porque la identidad dijo que no.
> Y para volver a dejarlo entrar hace falta una decisión explícita: confirmar seguro o rehabilitarlo.»*

### 2 · Marta se va de tiendas (1'30")

Abre **LW-Mover-Sponsors**:

- Disparador: cambio de **Department**.
- Tareas: avisar al manager y avisar a los co-sponsors. **Sin transferencia.**

*Run on demand* para **Marta R.** en el portal, o:

```powershell
python -m agentid demo4 mover
```

En Outlook llega el correo: *«Marta R. ha cambiado de departamento: revisa sus agentes»*, a Lucía (manager de Marta)
con copia a Jorge.

> *«El correo llega a alguien de tiendas que puede decidir. Que es exactamente lo que no pasó en julio.»*

### 3 · El arreglo de verdad (1')

Sponsors del **Asistente de Devoluciones FraSoHome**:

- Quita a **Marta R.**
- Añade a **Jorge P.** (persona) y al grupo **FraSoHome · Responsables de tienda** (grupo de Microsoft 365).

En el portal, o:

```powershell
python -m agentid demo4 sponsors
```

El CLI añade primero y quita después: el agente nunca se queda sin sponsor.

> *«Persona más grupo. La persona da la cara; el grupo hace que el sponsor sobreviva al siguiente cambio de
> organigrama.»*

### 4 · El remate (30")

> *«La demo 1 empezó con un agente activo, con sponsor, todo en verde, y nadie respondiendo por él. Ahora tiene
> sponsor de verdad, un workflow que avisa cuando alguien se mueve y una política que lo deja fuera si se tuerce.
> Nada de esto requiere tocar el agente.»*

---

## Volver al estado de partida

```powershell
python -m agentid ensayo reiniciar   # Marta sponsor, sin riesgo, contenedor reiniciado
```

## Si algo falla

| Síntoma | Causa | Qué hacer |
|---|---|---|
| CA-AG-01 no bloquea, o alterna bloqueo y éxito | El riesgo aún no ha llegado al acceso condicional | Compromete **al menos 10 min antes** de enseñarlo. Por eso va en clip |
| `confirmCompromised` devuelve error | API beta de riesgo de agentes | Entra → ID Protection → **Risky agents** → *Confirm compromised* |
| `demo4 descartar` no limpia el riesgo | Ídem | *Risky agents* → *Confirm safe* |
| `403 … not licensed` en `acceso`, `ciclo` o `demo4` | Faltan licencias | Activa la trial y repite el comando |
| La tarea de co-sponsors falla: *co-sponsor did not exist* | El agente tiene un solo sponsor | Es lo esperado: el aviso al manager sí llega |
| No llega el correo | Lucía o Jorge sin buzón | Asigna una licencia con Exchange Online. Plan B: captura del correo |
| 403 al cambiar sponsors | Falta *Agent ID Administrator* | Comprueba el rol de Nuria o hazlo en el portal |
