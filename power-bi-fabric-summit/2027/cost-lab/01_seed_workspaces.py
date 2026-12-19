"""D-22 · Dominios, workspaces, asignación a capacidad y dominio, roles y lakehouses del Cost Lab.

Idempotente: se puede relanzar; solo crea lo que falta. Guarda los ids en state.json.

Requisitos: ser admin de las capacidades del lab y Fabric Administrator (para dominios).
Uso:
    python 01_seed_workspaces.py [--config config.json]
"""
from __future__ import annotations

import argparse

from fabric_api import ApiError, Client, load_config, load_state, save_state

ROLE_KEYS = {"admins": "Admin", "members": "Member", "contributors": "Contributor", "viewers": "Viewer"}


def ensure_domains(c: Client, names: list[str]) -> dict[str, str]:
    try:
        existing = {d["displayName"]: d["id"] for d in c.paged("/admin/domains", key="domains")}
    except ApiError as e:
        print(f"!! No puedo leer dominios (¿eres Fabric Administrator?): {e}")
        return {}
    for name in names:
        if name not in existing:
            d = c.post("/admin/domains", {"displayName": name, "description": "FraSoHome Cost Lab"})
            existing[name] = d["id"]
            print(f"   dominio creado: {name}")
    return existing


def ensure_role(c: Client, ws_id: str, principal_id: str, role: str) -> None:
    current = {r["principal"]["id"]: r for r in c.paged(f"/workspaces/{ws_id}/roleAssignments")}
    if principal_id in current:
        if current[principal_id]["role"] != role:
            c.patch(f"/workspaces/{ws_id}/roleAssignments/{current[principal_id]['id']}", {"role": role})
        return
    c.post(f"/workspaces/{ws_id}/roleAssignments", {"principal": {"id": principal_id, "type": "User"}, "role": role})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_config(args.config)
    c = Client(cfg.get("tenant_id"))
    state = load_state()

    print("== Capacidades")
    caps = {k: c.capacity_id(v["name"]) for k, v in cfg["capacities"].items()}
    state["capacities"] = caps
    print("  ", caps)

    print("== Usuarios")
    users = {k: c.user_id(upn) for k, upn in cfg["users"].items()}
    state["users"] = users

    print("== Dominios")
    domains = ensure_domains(c, cfg["domains"])
    state["domains"] = domains

    print("== Workspaces")
    state.setdefault("workspaces", {})
    by_domain: dict[str, list[str]] = {}
    for ws in cfg["workspaces"]:
        cap_id = caps[ws["capacity"]]
        existing = c.find_workspace(ws["name"])
        if existing:
            ws_id = existing["id"]
            if existing.get("capacityId") != cap_id:
                c.post(f"/workspaces/{ws_id}/assignToCapacity", {"capacityId": cap_id})
        else:
            ws_id = c.post("/workspaces", {
                "displayName": ws["name"],
                "description": f"[Cost Lab] {ws['sin']}",
                "capacityId": cap_id,
            })["id"]
            print(f"   creado {ws['name']}")
        entry = {"id": ws_id, "name": ws["name"]}

        for key, role in ROLE_KEYS.items():
            for user_key in ws.get(key, []):
                ensure_role(c, ws_id, users[user_key], role)
        if ws.get("partner_owned"):
            # El consultor externo será admin; el dueño del lab se degrada a Member en 02 --as-partner
            ensure_role(c, ws_id, users["partner"], "Admin")

        if ws.get("lakehouse"):
            lh = c.create_item(ws_id, "Lakehouse", ws["lakehouse"], "FraSoHome Cost Lab")
            entry["lakehouse"] = {"id": lh["id"], "name": ws["lakehouse"]}

        if ws["key"] == "rtpoc":
            eh = c.create_item(ws_id, "Eventhouse", "eh_afluencia_tiendas", "POC de afluencia (piloto eterno)")
            entry["eventhouse"] = eh["id"]

        if ws.get("domain"):
            by_domain.setdefault(ws["domain"], []).append(ws_id)
        state["workspaces"][ws["key"]] = entry
        save_state(state)

    print("== Asignación a dominios (los workspaces con domain=null se quedan sin dominio a propósito)")
    for dom, ids in by_domain.items():
        if dom not in domains:
            print(f"!! dominio {dom} no disponible, salto")
            continue
        c.post(f"/admin/domains/{domains[dom]}/assignWorkspaces", {"workspacesIds": ids})

    save_state(state)
    print("\nHecho. state.json actualizado. Siguiente: python 02_seed_items.py")


if __name__ == "__main__":
    main()
