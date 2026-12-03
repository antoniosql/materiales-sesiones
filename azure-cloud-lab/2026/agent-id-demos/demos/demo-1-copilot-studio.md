# Demo 1 · ¿Quién responde por este agente?

**Puerta 1 · Copilot Studio** · 3'30" · Riesgo bajo (solo lectura) · Plan B: capturas de la slide 37

El Asistente de Devoluciones FraSoHome tiene identidad de agente, sponsor y actividad diaria. Todo está en verde.
Pero su sponsor, Marta, cambió de departamento hace meses y nadie responde de verdad por él.

---

## Teoría

### Copilot Studio da Agent ID automáticamente

Desde mayo de 2026, **cada agente nuevo de Copilot Studio nace con una identidad de agente** en Entra y no se puede
desactivar. Los agentes anteriores, que usaban app registrations, se migran desde el Power Platform admin center.

Todas esas identidades cuelgan del mismo blueprint: **Microsoft Copilot Studio agent identity blueprint**, un
blueprint global que gestiona Microsoft. Tú no gestionas sus credenciales: gobiernas cada identidad (sponsors,
atributos, acceso condicional) y su ciclo de vida. Ver [conceptos §2](conceptos.md#2--el-modelo-blueprint--identidad-de-agente--usuario-de-agente).

### Qué es el sponsor y por qué importa

El sponsor es el **responsable de negocio** del agente: la persona a la que se llama cuando hace algo raro, la que
decide si sigue haciendo falta y la que puede deshabilitarlo. Es **obligatorio** al crear una identidad de agente,
pero Entra no comprueba que siga siendo la persona adecuada. Si el sponsor cambia de equipo, su cuenta sigue activa y
el agente sigue «teniendo sponsor». Ver [conceptos §4](conceptos.md#4--owner-sponsor-y-manager).

### El token es del usuario

Cuando el Asistente responde a Álvaro en Teams, actúa **en nombre de Álvaro** (OBO): el token es de Álvaro. Por eso
el acceso condicional de esa conversación se aplica a Álvaro, no al agente. Ver
[conceptos §5](conceptos.md#5--tres-flujos-de-token-tres-sujetos-distintos).

### Los agentes tienen su propio rastro

Los sign-in logs de Entra tienen un filtro **Agent type** (*Agent Identity*, *Agent ID user*, *Blueprint*). Cada
evento muestra el **blueprint padre** de la identidad que pidió el token.

---

## Preparación

Una vez, al montar el tenant:

1. Crea el agente en Copilot Studio siguiendo [copilot-studio/README.md](../copilot-studio/README.md) y publícalo en
   Teams y Microsoft 365 Copilot.
2. Deja el estado de partida:

   ```powershell
   python -m agentid copilot
   ```

   Busca la identidad por nombre visible, pone a **Marta R.** como único sponsor y asigna
   `FraSoHome.Carril = Produccion`. Si encuentra varias identidades o ninguna, copia el object id desde
   Copilot Studio → **Settings → Advanced → Metadata → Entra Agent ID** a `COPILOT_AGENT_IDENTITY_ID` en `.env` y repite.

El día de la demo:

- `python -m agentid ensayo reiniciar` vuelve a poner a Marta como sponsor (la demo 4 la cambia).
- **Unas horas antes**, hazle dos o tres preguntas al Asistente en Teams como **Álvaro**: así hay inicios de sesión
  recientes para el paso 2.
- Ventanas abiertas:
  - Entra admin center → **Agent ID → All agent identities**, filtrado por *Asistente de Devoluciones*.
  - Entra admin center → **Users → Marta R.** → propiedades.
  - Entra admin center → **Sign-in logs**, últimas 24 h, filtro *Agent type = Agent Identity*.

---

## Paso a paso

### 1 · La ficha (1')

Abre la identidad del **Asistente de Devoluciones FraSoHome**. Enseña, en este orden:

1. **Blueprint:** *Microsoft Copilot Studio agent identity blueprint*. El mismo para todos los agentes de Copilot
   Studio del tenant.
2. **Sponsor:** Marta R.
3. **Owners:** ninguno.
4. **Permisos:** los conectores del agente aparecen como permisos de API sobre la identidad.

> *«Este agente se creó en marzo, con app registration. Lo migró Nuria en octubre, e hizo lo razonable: puso a la
> creadora como sponsor.»*

Lo mismo desde el CLI:

```powershell
python -m agentid ensayo estado    # «Puerta 1 · Asistente de Devoluciones FraSoHome: sponsors = Marta R.»
```

### 2 · El rastro (1')

Sign-in logs con el filtro **Agent type**. Aparece el Asistente pidiendo tokens cada vez que alguien le pregunta.
Abre un evento y señala el **blueprint padre**.

> *«Los agentes tienen su propio filtro en los logs. Aquí está el Asistente: activo, muy activo.»*

### 3 · El giro (1')

Abre **Marta R.**:

- **Department:** E-commerce.
- **Manager:** Lucía M., responsable de atención al cliente de e-commerce.

> *«Marta sigue en la empresa y su cuenta está activa. Para Entra, este agente tiene sponsor y todo está en verde.
> Pero Marta pasó a e-commerce en julio. Nadie le dijo a este agente que su sponsor ya no trabaja en tiendas.»*

### 4 · El remate (30") · slide 15

Sponsor activo ✅, departamento distinto ⚠️.

> *«Cuarenta personas de tienda usan este agente cada día, y la persona que debe responder por él no sabe que lo es.
> Ninguna alerta lo detecta, porque técnicamente no hay nada roto. Lo arreglamos en la demo 4.»*

---

## Qué tiene que quedar claro

- Tener sponsor no es lo mismo que tener a alguien que responde. Entra comprueba que exista, no que sea el adecuado.
- Ese hueco lo cierran dos controles que se ven en la demo 4: un **workflow de mover** que avisa cuando el sponsor
  cambia de departamento y **sponsors persona más grupo**.
- El rastro por tipo de agente permite saber qué agentes están activos y de qué blueprint vienen.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| No aparecen inicios de sesión del Asistente | Nadie le ha preguntado en las últimas horas. Pregúntale como Álvaro y espera unos minutos. Si no, capturas de la slide 37 |
| `python -m agentid copilot` encuentra varias identidades | Pon el object id en `COPILOT_AGENT_IDENTITY_ID` (ver Preparación) |
| La ficha no enseña sponsor | `python -m agentid copilot` o `python -m agentid ensayo reiniciar` |
