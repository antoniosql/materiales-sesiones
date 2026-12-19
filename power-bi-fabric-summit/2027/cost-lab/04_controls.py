"""D-7 · Aplica los controles que salen de la revisión mensual de 30 minutos (clip 6).

Lo que se puede hacer por API lo hace este script; lo que hoy solo existe en la interfaz lo imprime como
checklist al final. Guarda en state.json la hora del corte (antes/después) para situarlo en los clips.

Uso:
    python 04_controls.py --dry-run          # enseña lo que haría
    python 04_controls.py                    # aplica
    python 04_controls.py --retire-courses   # además desasigna de la capacidad los workspaces del curso
"""
from __future__ import annotations

import argparse
import datetime
import importlib

from fabric_api import ApiError, Client, load_config, load_state, save_state

seed = importlib.import_module("02_seed_items")

MANUAL = """
Checklist manual (no hay API pública o es solo interfaz a fecha de dic. 2026):
  [ ] Admin portal → Capacity settings → fshlabprod → Surge protection:
        - background: umbral de rechazo (p. ej. 80 %) y recuperación
        - por workspace: límite por defecto; FSH-Finanzas-Cierre = Mission critical; Sandbox-Stock-Prototipo = Blocked
  [ ] Capacity overage: revisar y fijar un umbral de gasto consciente (no es un tope duro)
  [ ] Portal de Azure → fshlabprod → on-demand billing para Spark con límite de CU (o mover el sandbox a F0)
  [ ] Admin portal → Copilot: designar fshlabmonitor como Fabric Copilot capacity para el grupo del piloto
  [ ] POC-RealTime-Afluencia: parar el Eventstream y desactivar Always-On / minimum consumption del Eventhouse
  [ ] Avisar a los dueños de las copias (Tiendas, Ecommerce) vía Govern → My items antes de retirarlas
  [ ] Pausa nocturna de fshlabprod: programar 99_capacity.ps1 (ver README)
  [ ] Activator: regla al 80 % del uso suavizado sobre Capacity overview events (si no se creó en D-21)
"""


def disable_refresh(c: Client, ws_id: str, ds_id: str, dry: bool) -> None:
    if dry:
        print(f"   [dry] desactivar refresco {ds_id}")
        return
    c.patch(f"/groups/{ws_id}/datasets/{ds_id}/refreshSchedule", {"value": {"enabled": False}}, api="pbi")


def set_refresh_once(c: Client, ws_id: str, ds_id: str, tz: str, dry: bool) -> None:
    if dry:
        print(f"   [dry] refresco 1/día {ds_id}")
        return
    c.patch(f"/groups/{ws_id}/datasets/{ds_id}/refreshSchedule", {"value": {
        "enabled": True, "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "times": ["06:00"], "localTimeZoneId": tz}}, api="pbi")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--retire-courses", action="store_true")
    args = ap.parse_args()
    cfg, state, dry = load_config(args.config), load_state(), args.dry_run
    c = Client(cfg.get("tenant_id"))

    print("== 1. Copias del modelo de Ventas y contenido P1 muerto")
    for key, m in state.get("models", {}).items():
        ws_key = key.split(":", 1)[0]
        try:
            if ws_key == "mkt":
                set_refresh_once(c, m["ws"], m["id"], cfg["timezone"], dry)
                print(f"   {key}: 8 → 1 refresco/día")
            else:
                disable_refresh(c, m["ws"], m["id"], dry)
                print(f"   {key}: refresco desactivado (retirada anunciada)")
        except ApiError as e:
            print(f"   {key}: {str(e)[:200]} (si se refresca desde nb_50, edita su lista en CFG)")

    print("== 2. Gemela sin mantenimiento → incremental + mantenimiento")
    if not dry:
        state["twin_mode"] = "fixed"
        spec = next(s for s in seed.NOTEBOOKS if s[0] == "twin_bad")
        seed.upsert_notebook(c, state, cfg, spec, {"twin_mode": "fixed"})
        fix = state["items"]["fix_twin"]
        seed.run_now(c, fix["ws"], fix["id"])
        print("   nb_10 en modo 'fixed' y nb_90 (OPTIMIZE VORDER + VACUUM) lanzado")
    else:
        print("   [dry] nb_10 → fixed; lanzar nb_90")

    if args.retire_courses:
        print("== 3. Workspaces del curso: fuera de la capacidad (reversible con assignToCapacity)")
        for ws_key in ("curso1", "curso2", "curso3"):
            ws = state["workspaces"].get(ws_key)
            if not ws:
                continue
            if dry:
                print(f"   [dry] unassign {ws['name']}")
            else:
                c.post(f"/workspaces/{ws['id']}/unassignFromCapacity")
                print(f"   {ws['name']} desasignado")

    if not dry:
        state["controls_applied_at"] = datetime.datetime.now().isoformat(timespec="minutes")
        save_state(state)
        print(f"\nCorte antes/después registrado: {state['controls_applied_at']}")
    print(MANUAL)


if __name__ == "__main__":
    main()
