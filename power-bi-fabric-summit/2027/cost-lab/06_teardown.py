"""D-0 (tras grabar) · Borra los workspaces del lab en Fabric. NO toca Azure (ver 06_teardown_azure.ps1).

Es destructivo: sin --yes solo enseña lo que borraría.
    python 06_teardown.py            # simulación
    python 06_teardown.py --yes      # borra los workspaces que están en state.json

El workspace del partner tiene como único admin al consultor: si su cuenta está desactivada, reactívala un
momento o bórralo desde el Admin portal.
"""
from __future__ import annotations

import argparse

from fabric_api import ApiError, Client, load_config, load_state, save_state


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--yes", action="store_true", help="borrar de verdad")
    args = ap.parse_args()
    cfg, state = load_config(args.config), load_state()
    c = Client(cfg.get("tenant_id"))
    for key, ws in list(state.get("workspaces", {}).items()):
        if not args.yes:
            print(f"[simulación] borraría {ws['name']} ({ws['id']})")
            continue
        try:
            c.delete(f"/workspaces/{ws['id']}")
            print(f"borrado {ws['name']}")
            state["workspaces"].pop(key)
            save_state(state)
        except ApiError as e:
            print(f"!! {ws['name']}: {str(e)[:200]}")
    if not args.yes:
        print("\nNada borrado. Repite con --yes para borrar.")


if __name__ == "__main__":
    main()
