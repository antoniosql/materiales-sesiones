# FraSoHome Cost Lab · scripts

Código del laboratorio de costes para la sesión **"Autopsy of a Fabric migration"** (Power BI & Fabric Summit 2027).
**Qué es:** un entorno F4 + F2 que corre 21 días (14 "antes" con los errores de coste sembrados y 7 "después" con los controles aplicados), para que la Capacity Metrics app y la Chargeback app enseñen el antes y el después en la misma ventana de 14 días. Contexto de la sesión en `../README.md`.

> `config.json`, `state.json`, `.auth/`, `evidence/` y `.venv/` están en `.gitignore`: no se suben al repo.

> **Estado:** los 11 notebooks pasan una prueba local completa con Spark + Delta OSS (`tests/smoke_local.py`).
> Los scripts de API **no se han ejecutado contra un tenant real**: la primera pasada (D-24/D-21) es también la
> prueba. Los puntos con más riesgo están marcados en *Riesgos conocidos*.

## Qué hay

| Fichero | Cuándo | Qué hace |
|---|---|---|
| `config.example.json` | — | Plantilla. Cópiala a `config.json` (no se versiona) |
| `00_provision.ps1` | D-24 | Grupo de recursos, capacidades **F4** (prod) y **F2** (monitor), presupuesto con alertas 50/80/100 % y previsión; `-CreateTestUsers` crea laura/marta/ivan/consultor |
| `01_seed_workspaces.py` | D-22 | Dominios, 17 workspaces, capacidad, dominio (salvo los que deben quedar sin dominio), roles, lakehouses y Eventhouse |
| `02_seed_items.py` | D-21 | Notebooks (con parámetros inyectados), programaciones, 8 modelos import sintéticos con 8 refrescos/día. `--run-generator` genera los datos |
| `02_seed_items.py --as-partner` | D-21 | Como `consultor.externo@`: notebook + pipeline horario del partner; el dueño del lab baja a Member |
| `03_activity_playwright.py` | Diario | Los usuarios de prueba abren solo los informes vivos (actividad y usuarios activos reales) |
| `04_controls.py` | D-7 | Aplica los controles de la revisión de 30': copias a 1 refresco o retiradas, gemela arreglada, cursos fuera de capacidad; imprime el checklist manual |
| `05_evidence.py` | Cuando quieras | CSV de artefactos sin uso, roles por workspace (avisa de admin único) y actividad |
| `06_teardown.py` / `06_teardown_azure.ps1` | Tras grabar | Borra workspaces (con `--yes`) y el grupo de recursos (pide confirmación escrita) |
| `99_capacity.ps1` | Semana "después" | Pausa / reanuda / estado de una capacidad |
| `notebooks/` | — | Fuente de los notebooks (`.py` con celdas `# %%`); `02` los convierte a ipynb |
| `tests/smoke_local.py` | Antes de D-21 | Prueba local de los notebooks (Linux/WSL) |

### Los notebooks y su "pecado"

| Notebook | Workspace | Programación | Estación |
|---|---|---|---|
| `nb_00_generate_frasohome` | Bronze | Una vez | Datos FraSoHome sintéticos (`ventas_rows`, 50 M por defecto) |
| `nb_01_medallion_daily` | Gold | 03:00 | Referencia "buena": MERGE incremental + mantenimiento semanal |
| `nb_05_arrivals` | Bronze | Cada hora (:00) | Ventas nuevas: fuente común de las gemelas |
| `nb_10_twin_unmaintained` | OneLake-Lab | Cada hora (:15) | **Gemela mala**: append en ficheros pequeños + overwrite diario particionado por día, sin V-Order/OPTIMIZE/VACUUM |
| `nb_11_twin_maintained` | OneLake-Lab | Cada hora (:20) | **Gemela buena**: MERGE + auto compaction + V-Order + VACUUM semanal |
| `nb_12_measure_twins` | OneLake-Lab | 23:30 | Ficheros, tamaño actual, tamaño real en OneLake y versiones → `twin_metrics` |
| `nb_20_finance_full_reload` | Finanzas | 01:00, 08:00, 12:00 | M3: recarga completa; en `finance_close_dates` se carga durante `finance_close_minutes` |
| `nb_30_stock_prototype` | Sandbox | Cada 15' | M4: sesión Spark retenida sondeando sin trabajo útil |
| `nb_40_partner_integration` | Partner | Pipeline horario | M5: falla cuando se desactiva la cuenta del consultor |
| `nb_50_refresh_models` | Monitorización | 8/día | Solo si el servicio no acepta programar el refresco de los modelos sintéticos |
| `nb_90_fix_twin` | OneLake-Lab | D-7 (lo lanza `04`) | OPTIMIZE VORDER + VACUUM + propiedades |

## Requisitos

- Windows con PowerShell 7, **Azure CLI** (`az login` al tenant de FraSoHome) y **Python 3.11+**.
- Permisos: Contributor en la suscripción; **Fabric Administrator** (dominios y APIs de admin); admin de las capacidades del lab.
- `python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt; playwright install chromium`

## Orden de ejecución

```powershell
copy config.example.json config.json         # y rellénalo (tenant, suscripción, usuarios, fechas)
.\00_provision.ps1 -CreateTestUsers           # D-24 · empiezan a facturar las capacidades
python 01_seed_workspaces.py                  # D-22
python 02_seed_items.py --run-generator       # D-21 · espera a que nb_00 termine (Monitor hub)
python 02_seed_items.py --as-partner          # D-21 · inicia sesión como consultor.externo@
python 03_activity_playwright.py --login laura   # una vez por usuario: laura, marta, ivan
# … 14 días "antes" …
python 05_evidence.py --days 7                # D-8 · comprueba que los pecados se ven
python 04_controls.py --dry-run               # D-7 · revisa
python 04_controls.py --retire-courses        # D-7 · aplica + checklist manual
# … 7 días "después" …
python 05_evidence.py --days 14               # D-0 · evidencias para slides
python 06_teardown.py --yes; .\06_teardown_azure.ps1   # tras grabar
```

Ajusta `schedule_window.start/end` y `finance_close_dates` a tus fechas reales antes de `02`.

## Siembra manual (no tiene API o es más rápido a mano)

**D-22, antes de sembrar**
- [ ] Instalar la **Capacity Metrics app** (experiencia GA y la nueva en preview) y la **Chargeback app**; activar *Show user data*.
- [ ] Desplegar **FUAM** desde `microsoft/fabric-toolbox` en `FSH-Monitorizacion`.
- [ ] Activar **workspace monitoring** en `FSH-OneLake-Lab`, `FSH-Finanzas-Cierre` y `Sandbox-Stock-Prototipo` (no rellena el histórico).

**D-21**
- [ ] `POC-RealTime-Afluencia`: Eventstream con la fuente de ejemplo *Bicycles* → `eh_afluencia_tiendas`; activar Always-On / minimum consumption.
- [ ] `POC-Copilot`: data agent sobre `lh_gold`; hacerle unas preguntas en días alternos.
- [ ] Informes **vivos**: en `FSH-Ventas-Gold` (modelo Direct Lake sobre `fact_ventas`), `FSH-Ventas-Marketing` (sobre su copia) y `FSH-Finanzas-Cierre` (sobre `cierre_mensual`), con *Auto-create report* basta. Copia las URL a `config.json → playwright.reports`.
- [ ] Gemelas: crea dos modelos Direct Lake, uno **on SQL endpoint** sobre `fact_ventas_sin_mantenimiento` y otro **on OneLake** sobre `fact_ventas_mantenida`, y un informe mínimo sobre cada uno.
- [ ] Real-Time hub → **Capacity overview events** → Activator con la plantilla de alertas (80 % suavizado + cambio de estado).

**D-10** — desactivar `consultor.externo@` en Entra ID (estación M5).

## Programar tareas en tu equipo (opcional; ningún script se queda corriendo)

Los scripts terminan solos. Si quieres la actividad diaria y la pausa nocturna automáticas, créalas tú con el Programador de tareas:

```powershell
# Actividad diaria a las 09:30
schtasks /Create /TN "CostLab-Activity" /SC DAILY /ST 09:30 /TR "C:\repos\materiales-sesiones\power-bi-fabric-summit\2027\cost-lab\.venv\Scripts\python.exe C:\repos\materiales-sesiones\power-bi-fabric-summit\2027\cost-lab\03_activity_playwright.py"
# Semana "después": pausa 22:00 y reanuda 07:00
schtasks /Create /TN "CostLab-Pause"  /SC DAILY /ST 22:00 /TR "pwsh -File C:\repos\materiales-sesiones\power-bi-fabric-summit\2027\cost-lab\99_capacity.ps1 -Action suspend -Role prod"
schtasks /Create /TN "CostLab-Resume" /SC DAILY /ST 07:00 /TR "pwsh -File C:\repos\materiales-sesiones\power-bi-fabric-summit\2027\cost-lab\99_capacity.ps1 -Action resume -Role prod"
# Al terminar: schtasks /Delete /TN "CostLab-Activity" /F  (ídem Pause y Resume)
```

La pausa necesita el equipo encendido a esas horas; si no, usa Azure Automation con los mismos comandos `az rest`.

## Calibración

- **Throttling insuficiente** en la F4: sube `finance_close_minutes` o añade días a `finance_close_dates`.
- **Throttling excesivo** (todo estrangulado, no solo el cierre): baja `stock_prototype_hold_seconds` o `ventas_rows`.
- **El fallback de Direct Lake no salta**: sube `unmaintained_files_per_day_partition` (cada unidad añade ≈731 ficheros tras el overwrite de las 02:00). Revisa el guardrail del SKU en Learn.
- Coste estimado del lab: ≈500 $ (ver 03); el presupuesto avisa al 50/80/100 %.

## Riesgos conocidos (primera ejecución)

| Punto | Qué puede pasar | Plan B |
|---|---|---|
| `jobType` de las programaciones | El script prueba `RunNotebook` y luego `DefaultJob` (pipelines: `Pipeline`, `DefaultJob`) | Programar a mano desde el item |
| `definition.pbism` de los modelos | Se prueba la versión `1.0` y luego la `4.0` | Crear un modelo con la definición de `model_bim()` desde Tabular Editor |
| Refresco programado de modelos sin origen de datos | El servicio puede no aceptarlo | Fallback automático: `nb_50` refresca con semantic-link 8 veces/día |
| Surge protection por workspace | Solo por interfaz (sin API pública a dic. 2026) | Checklist de `04_controls.py` |
| Hora de los notebooks | Spark corre en UTC; los notebooks usan `Europe/Madrid` para sus decisiones horarias | — |
| Propiedades V-Order / `OPTIMIZE … VORDER` | Específicas de Fabric; la prueba local las neutraliza | — |
