# Demos paso a paso · Microsoft Entra Agent ID

Guía de las cuatro demos de la sesión **«Identidad, acceso y ciclo de vida de agentes con Microsoft Entra Agent ID»**
(Azure Cloud Lab 2026), sobre el caso **FraSoHome**. Cada demo explica primero la teoría que hay detrás y después
los pasos, con el portal y con el CLI `agentid`.

| Demo | Documento | Qué enseña | Agente |
|---|---|---|---|
| — | [Conceptos](conceptos.md) | Blueprint, identidad de agente, los ids (`agentIdentityId`, `appId`…), owner y sponsor, flujos de token, atributos, acceso condicional, ID Protection y ciclo de vida | — |
| 1 | [¿Quién responde por este agente?](demo-1-copilot-studio.md) | El Agent ID que Copilot Studio crea solo, el sponsor y el rastro en los logs | Asistente de Devoluciones FraSoHome (Copilot Studio) |
| 2 | [El rol que no viaja](demo-2-foundry.md) | Identidad compartida del proyecto frente a identidad propia del agente; RBAC con mínimo privilegio | `frasohome-returns` (Foundry + servidor MCP) |
| 3 | [Sin secretos](demo-3-sin-secretos.md) | Blueprint de IT con federated credential sobre una managed identity; el flujo de token en tres pasos | `fs-triage-devoluciones` (Container Apps) |
| 4 | [Cuando el agente se tuerce y cuando Marta se va](demo-4-riesgo-y-ciclo-de-vida.md) | Acceso condicional por atributo y riesgo, ID Protection, Lifecycle Workflows y sponsors | `fs-triage-devoluciones` y el Asistente de Devoluciones |

Si es la primera vez, lee [conceptos.md](conceptos.md) antes de las demos: las cuatro usan el mismo vocabulario.

## El escenario en un vistazo

FraSoHome es una cadena ficticia de retail de hogar. Tres agentes llegan al mismo directorio de Entra por
**tres puertas** distintas:

| Puerta | Quién crea el blueprint | Agente |
|---|---|---|
| 1 · Copilot Studio | Microsoft (un blueprint global para todos los agentes de Copilot Studio) | Asistente de Devoluciones FraSoHome |
| 2 · Foundry Agent Service | Foundry (uno por proyecto y uno por agente) | `frasohome-returns` |
| 3 · Agente propio | IT de FraSoHome (`FraSoHome · Agentes de operaciones`) | `fs-triage-devoluciones` |

| Persona | Papel en las demos |
|---|---|
| **Nuria** | Administradora de Entra (IT). Es `ADMIN_UPN` y quien ejecuta el CLI |
| **Marta R.** | Pasó de Tiendas a E-commerce en julio de 2026. Sigue siendo sponsor del Asistente de Devoluciones (demos 1 y 4) |
| **Jorge P.** | Director de Operaciones de Tienda. Antiguo manager de Marta y nuevo sponsor del Asistente (demo 4) |
| **Álvaro G.** | Store Manager. Usa el Asistente en Teams (genera los inicios de sesión de la demo 1) |
| **Lucía M.** | Responsable de Atención al Cliente de e-commerce. Sponsor de `fs-triage-devoluciones` y manager de Marta |
| **David L.** | Desarrollador de e-commerce. Owner de `fs-triage-devoluciones` |

Todo está definido en [config/escenario.yaml](../config/escenario.yaml).

## Antes de empezar

El entorno tiene que estar desplegado: [DESPLIEGUE.md](../DESPLIEGUE.md). Después, en cada ensayo:

```powershell
.\.venv\Scripts\Activate.ps1
python -m agentid ensayo reiniciar   # deja las cuatro demos en su estado de partida
python -m agentid ensayo estado      # foto rápida: sponsor del Asistente, identidad de triage y URL del MCP
```

`ensayo reiniciar` arranca las Container Apps si estaban paradas, vuelve a poner a Marta como sponsor, deja el rol
de la demo 2 solo en la identidad compartida, limpia el riesgo de `fs-triage-devoluciones` y vacía los resultados
del triage. **Hazlo al menos 30 minutos antes de la sesión**: el acceso condicional y el riesgo tardan en propagarse.

Entre ensayos, `python -m agentid pausa parar` detiene las Container Apps para no pagar cómputo.
