"""D-21 · Notebooks, programaciones, modelos semánticos y pipeline del Cost Lab ("los pecados").

Uso:
    python 02_seed_items.py                       # notebooks + schedules + modelos (como dueño del lab)
    python 02_seed_items.py --run-generator       # además lanza nb_00 (genera los datos; tarda)
    python 02_seed_items.py --as-partner          # SOLO el workspace del partner, autenticado como
                                                  # consultor.externo@ (abre el navegador)
    python 02_seed_items.py --reschedule          # vuelve a crear las programaciones aunque existan

Los modelos semánticos "copia" generan sus datos en Power Query (sin origen ni credenciales), así que cada
refresco consume CU de verdad sin configurar conexiones.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re

from fabric_api import ApiError, Client, b64, load_config, load_state, save_state

HERE = pathlib.Path(__file__).resolve().parent
NB_DIR = HERE / "notebooks"

# (clave, workspace, fichero, programación, descripción)
# programación: ("cron", minutos, "HH:MM" de inicio) | ("daily", ["HH:MM", ...]) | None
NOTEBOOKS = [
    ("generate",   "bronze",     "nb_00_generate_frasohome.py",   None,                         "Generador sintético (una vez)"),
    ("medallion",  "gold",       "nb_01_medallion_daily.py",      ("daily", ["03:00"]),          "Medallion incremental diario"),
    ("arrivals",   "bronze",     "nb_05_arrivals.py",             ("cron", 60, "00:00"),         "Llegada horaria de ventas"),
    ("twin_bad",   "onelakelab", "nb_10_twin_unmaintained.py",    ("cron", 60, "00:15"),         "Gemela sin mantenimiento"),
    ("twin_good",  "onelakelab", "nb_11_twin_maintained.py",      ("cron", 60, "00:20"),         "Gemela mantenida"),
    ("measure",    "onelakelab", "nb_12_measure_twins.py",        ("daily", ["23:30"]),          "Medición diaria de gemelas"),
    ("finance",    "finanzas",   "nb_20_finance_full_reload.py",  ("daily", ["01:00", "08:00", "12:00"]), "Recarga completa de Finanzas"),
    ("stock",      "sandbox",    "nb_30_stock_prototype.py",      ("cron", 15, "00:05"),         "Prototipo de stock (sesión ociosa)"),
    ("fix_twin",   "onelakelab", "nb_90_fix_twin.py",             None,                          "Arreglo de la gemela (D-7)"),
]
PARTNER_NOTEBOOK = ("partner", "partner", "nb_40_partner_integration.py", None, "Integración del partner")
REFRESH_NOTEBOOK = ("refresh_models", "monitor", "nb_50_refresh_models.py", None, "Refresco de modelos (fallback)")

# Modelos import sintéticos: (workspace, nombre, refrescos al día)
EIGHT_TIMES = ["06:00", "08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00"]
MODELS = [
    ("mkt",     "Ventas (copia Marketing)", EIGHT_TIMES),
    ("tiendas", "Ventas (copia Tiendas)",   EIGHT_TIMES),
    ("ecom",    "Ventas (copia Ecommerce)", EIGHT_TIMES),
] + [("p1dead", f"Comercial_P1_{n}", EIGHT_TIMES) for n in
     ("Objetivos2023", "Campañas_Navidad", "Ranking_Vendedores", "Rotura_Stock", "KPIs_Semanales")]


# ----------------------------------------------------------------- notebooks
def py_to_ipynb(source: str, params_cell: str, default_lh: dict | None) -> str:
    """Convierte un .py con marcadores '# %%' a ipynb (kernel synapse_pyspark) con la celda de parámetros delante."""
    cells = [{"cell_type": "code", "metadata": {"tags": ["parameters"]}, "source": params_cell.splitlines(True),
              "outputs": [], "execution_count": None}]
    for chunk in re.split(r"^# %%", source, flags=re.M):
        if not chunk.strip():
            continue
        if chunk.startswith(" [markdown]"):
            lines = [re.sub(r"^# ?", "", ln) for ln in chunk.splitlines(True)[1:]]
            cells.append({"cell_type": "markdown", "metadata": {}, "source": lines})
        else:
            body = chunk.split("\n", 1)[1] if "\n" in chunk else ""
            cells.append({"cell_type": "code", "metadata": {}, "source": body.strip("\n").splitlines(True),
                          "outputs": [], "execution_count": None})
    meta = {
        "kernel_info": {"name": "synapse_pyspark"},
        "kernelspec": {"name": "synapse_pyspark", "display_name": "Synapse PySpark", "language": "Python"},
        "language_info": {"name": "python"},
        "microsoft": {"language": "python"},
    }
    if default_lh:
        meta["dependencies"] = {"lakehouse": default_lh}
    return json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": meta, "cells": cells}, ensure_ascii=False)


def params_cell(state: dict, cfg: dict, overrides: dict | None = None) -> str:
    paths = {k: f"abfss://{w['id']}@onelake.dfs.fabric.microsoft.com/{w['lakehouse']['id']}"
             for k, w in state["workspaces"].items() if w.get("lakehouse")}
    run_cfg = dict(cfg["scale"])
    run_cfg.update(overrides or {})
    return ("# Generado por 02_seed_items.py: no editar a mano (se sobrescribe)\n"
            f"P = {json.dumps(paths, indent=1)}\n"
            f"CFG = {json.dumps(run_cfg, indent=1, ensure_ascii=False)}\n")


def upsert_notebook(c: Client, state: dict, cfg: dict, spec: tuple, overrides: dict | None = None) -> str:
    key, ws_key, file, _, desc = spec
    ws = state["workspaces"][ws_key]
    lh = ws.get("lakehouse")
    default_lh = ({"default_lakehouse": lh["id"], "default_lakehouse_name": lh["name"],
                   "default_lakehouse_workspace_id": ws["id"]} if lh else None)
    nb_json = py_to_ipynb((NB_DIR / file).read_text(encoding="utf-8"), params_cell(state, cfg, overrides), default_lh)
    definition = {"format": "ipynb", "parts": [
        {"path": "notebook-content.ipynb", "payload": b64(nb_json), "payloadType": "InlineBase64"}]}
    name = file.removesuffix(".py")
    item = c.find_item(ws["id"], name, "Notebook")
    if item:
        c.update_definition(ws["id"], item["id"], definition)
        print(f"   notebook actualizado: {ws['name']}/{name}")
    else:
        item = c.create_item(ws["id"], "Notebook", name, desc, definition=definition)
        print(f"   notebook creado: {ws['name']}/{name}")
    state.setdefault("items", {})[key] = {"ws": ws["id"], "id": item["id"], "type": "Notebook", "name": name}
    save_state(state)
    return item["id"]


# ----------------------------------------------------------------- schedules
def schedule_config(sched: tuple, cfg: dict) -> dict:
    win = cfg["schedule_window"]
    base = {"startDateTime": win["start"], "endDateTime": win["end"], "localTimeZoneId": cfg["timezone"]}
    if sched[0] == "cron":
        _, minutes, start_hhmm = sched
        base["startDateTime"] = win["start"][:11] + start_hhmm + ":00"
        return {**base, "type": "Cron", "interval": minutes}
    return {**base, "type": "Daily", "times": sched[1]}


def ensure_schedule(c: Client, ws_id: str, item_id: str, sched: tuple, cfg: dict, job_types: list[str],
                    force: bool) -> None:
    for jt in job_types:
        path = f"/workspaces/{ws_id}/items/{item_id}/jobs/{jt}/schedules"
        try:
            existing = list(c.paged(path))
        except ApiError:
            continue  # este jobType no aplica a este item; probamos el siguiente
        if existing and not force:
            print(f"      ya programado ({jt})")
            return
        for s in existing:
            c.delete(f"{path}/{s['id']}")
        c.post(path, {"enabled": True, "configuration": schedule_config(sched, cfg)})
        print(f"      programado ({jt}): {sched}")
        return
    raise ApiError(f"No he podido programar el item {item_id} con ningún jobType de {job_types}")


def run_now(c: Client, ws_id: str, item_id: str, job_type: str = "RunNotebook") -> None:
    c.post(f"/workspaces/{ws_id}/items/{item_id}/jobs/instances?jobType={job_type}", wait_lro=False)


# ------------------------------------------------------------ semantic models
def model_bim(rows: int, seed_name: str) -> str:
    m = [
        "let",
        f"    N = {rows},",
        '    T = Table.FromList(List.Numbers(1, N), Splitter.SplitByNothing(), {"Id"}),',
        '    Fecha = Table.AddColumn(T, "Fecha", each #date(2025, 1, 1) + #duration(Number.Mod([Id] * 7919, 730), 0, 0, 0), type date),',
        '    Tienda = Table.AddColumn(Fecha, "Tienda", each {"S001","S002","S003","S004","S005","ONLINE"}{Number.Mod([Id], 6)}, type text),',
        '    Producto = Table.AddColumn(Tienda, "Producto", each "P" & Text.From(1000 + Number.Mod([Id] * 31, 2000)), type text),',
        '    Importe = Table.AddColumn(Producto, "Importe", each Number.Round(Number.RandomBetween(9, 900), 2), type number),',
        '    Tipado = Table.TransformColumnTypes(Importe, {{"Id", Int64.Type}})',
        "in",
        "    Tipado",
    ]
    model = {
        "compatibilityLevel": 1604,
        "model": {
            "culture": "es-ES",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": [{
                "name": "Ventas",
                "columns": [
                    {"name": "Id", "dataType": "int64", "sourceColumn": "Id", "summarizeBy": "none"},
                    {"name": "Fecha", "dataType": "dateTime", "sourceColumn": "Fecha", "formatString": "dd/mm/yyyy"},
                    {"name": "Tienda", "dataType": "string", "sourceColumn": "Tienda"},
                    {"name": "Producto", "dataType": "string", "sourceColumn": "Producto"},
                    {"name": "Importe", "dataType": "double", "sourceColumn": "Importe"},
                ],
                "partitions": [{"name": "Ventas", "mode": "import", "source": {"type": "m", "expression": m}}],
                "measures": [{"name": "Ventas netas", "expression": "SUM ( Ventas[Importe] )", "formatString": "#,0.00 €"}],
            }],
            "annotations": [{"name": "CostLab", "value": seed_name}],
        },
    }
    return json.dumps(model, ensure_ascii=False, indent=1)


PBISM_VERSIONS = [{"version": "1.0"}, {"version": "4.0", "settings": {}}]


def upsert_model(c: Client, state: dict, cfg: dict, ws_key: str, name: str, times: list[str]) -> bool:
    """Crea el modelo y programa sus refrescos. Devuelve False si el servicio no acepta la programación
    (modelo sin origen de datos): entonces se refresca desde nb_50 (fallback)."""
    ws = state["workspaces"][ws_key]
    item = c.find_item(ws["id"], name, "SemanticModel")
    if not item:
        bim = b64(model_bim(int(cfg["scale"]["import_model_rows"]), name))
        for pbism in PBISM_VERSIONS:
            definition = {"parts": [
                {"path": "model.bim", "payload": bim, "payloadType": "InlineBase64"},
                {"path": "definition.pbism", "payload": b64(json.dumps(pbism)), "payloadType": "InlineBase64"}]}
            try:
                item = c.create_item(ws["id"], "SemanticModel", name, "Copia import (Cost Lab)", definition=definition)
                break
            except ApiError as e:
                print(f"      definition.pbism {pbism['version']} rechazado: {str(e)[:200]}")
        if not item:
            raise ApiError(f"No he podido crear el modelo {name}")
        print(f"   modelo creado: {ws['name']}/{name}")
    ds = item["id"]
    state.setdefault("models", {})[f"{ws_key}:{name}"] = {"ws": ws["id"], "id": ds, "times": times}
    save_state(state)
    try:
        c.post(f"/groups/{ws['id']}/datasets/{ds}/refreshes", {"notifyOption": "NoNotification"}, api="pbi")
    except ApiError as e:
        print(f"      (primer refresco no lanzado: {str(e)[:200]})")
    try:
        c.patch(f"/groups/{ws['id']}/datasets/{ds}/refreshSchedule", {"value": {
            "enabled": True, "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "times": times, "localTimeZoneId": cfg["timezone"], "notifyOption": "NoNotification"}}, api="pbi")
        print(f"      {len(times)} refrescos/día (programación del servicio)")
        return True
    except ApiError as e:
        print(f"      programación de refresco rechazada, se usará nb_50: {str(e)[:200]}")
        return False


# ------------------------------------------------------------------ partner
def seed_partner(cfg: dict, state: dict) -> None:
    upn = cfg["users"]["partner"]
    print(f"== Workspace del partner, autenticado como {upn} (se abrirá el navegador)")
    c = Client(cfg.get("tenant_id"), interactive=True, login_hint=upn)
    nb_id = upsert_notebook(c, state, cfg, PARTNER_NOTEBOOK)
    ws_id = state["workspaces"]["partner"]["id"]
    pipeline = {"properties": {"activities": [{
        "name": "Integracion_marketplace", "type": "TridentNotebook", "dependsOn": [],
        "policy": {"timeout": "0.01:00:00", "retry": 0},
        "typeProperties": {"notebookId": nb_id, "workspaceId": ws_id}}]}}
    definition = {"parts": [{"path": "pipeline-content.json", "payload": b64(json.dumps(pipeline)),
                             "payloadType": "InlineBase64"}]}
    pl = c.create_item(ws_id, "DataPipeline", "pl_integracion_horaria", "Integración con el marketplace (partner)",
                       definition=definition)
    ensure_schedule(c, ws_id, pl["id"], ("cron", 60, "00:30"), cfg, ["Pipeline", "DefaultJob"], force=False)
    state.setdefault("items", {})["partner_pipeline"] = {"ws": ws_id, "id": pl["id"], "type": "DataPipeline"}

    # El dueño del lab baja a Member: el consultor queda como único admin (estación M5)
    owner_id = c.user_id(cfg["lab_owner"])
    for r in c.paged(f"/workspaces/{ws_id}/roleAssignments"):
        if r["principal"]["id"] == owner_id and r["role"] == "Admin":
            c.patch(f"/workspaces/{ws_id}/roleAssignments/{r['id']}", {"role": "Member"})
            print(f"   {cfg['lab_owner']} pasa a Member en {state['workspaces']['partner']['name']}")
    save_state(state)


# --------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--as-partner", action="store_true")
    ap.add_argument("--run-generator", action="store_true")
    ap.add_argument("--reschedule", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    state = load_state()
    if not state.get("workspaces"):
        raise SystemExit("Primero ejecuta 01_seed_workspaces.py")

    if args.as_partner:
        seed_partner(cfg, state)
        return

    c = Client(cfg.get("tenant_id"))
    print("== Notebooks y programaciones")
    for spec in NOTEBOOKS:
        overrides = {"twin_mode": state.get("twin_mode", "unmaintained")} if spec[0] == "twin_bad" else None
        nb_id = upsert_notebook(c, state, cfg, spec, overrides)
        if spec[3]:
            ensure_schedule(c, state["workspaces"][spec[1]]["id"], nb_id, spec[3], cfg,
                            ["RunNotebook", "DefaultJob"], args.reschedule)

    print("== Modelos semánticos import (refrescos que consumen CU)")
    fallback = [f"{ws_key}:{name}" for ws_key, name, times in MODELS
                if not upsert_model(c, state, cfg, ws_key, name, times)]
    if fallback:
        print("== Fallback: nb_50 refresca los modelos sin programación del servicio")
        models = [state["models"][k] for k in fallback]
        nb_id = upsert_notebook(c, state, cfg, REFRESH_NOTEBOOK, {"models": models})
        ensure_schedule(c, state["workspaces"]["monitor"]["id"], nb_id, ("daily", EIGHT_TIMES), cfg,
                        ["RunNotebook", "DefaultJob"], args.reschedule)

    if args.run_generator:
        gen = state["items"]["generate"]
        run_now(c, gen["ws"], gen["id"])
        print("== nb_00 lanzado. Sigue su ejecución en el Monitor hub antes de que empiecen las programaciones.")

    print("\nHecho. Pasos manuales pendientes: ver README, sección 'Siembra manual'.")


if __name__ == "__main__":
    main()
