"""Recoge evidencias del lab en CSV para preparar slides y comprobar que los "pecados" se ven.

- Artefactos sin uso (Unused artifacts API, preview: modelos, informes y paneles sin uso en 30 días)
- Usuarios y roles por workspace (detecta el único admin externo)
- Eventos de actividad de los últimos N días, filtrados a los workspaces del lab

Requiere Fabric Administrator (APIs de admin). Uso:
    python 05_evidence.py --days 7
"""
from __future__ import annotations

import argparse
import csv
import datetime
import pathlib

from fabric_api import ApiError, Client, load_config, load_state

HERE = pathlib.Path(__file__).resolve().parent


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = sorted({k for r in rows for k in r})
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in keys})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--days", type=int, default=7)
    args = ap.parse_args()
    cfg, state = load_config(args.config), load_state()
    c = Client(cfg.get("tenant_id"))
    out = HERE / "evidence" / datetime.date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    lab = {w["id"]: w["name"] for w in state["workspaces"].values()}

    unused, users = [], []
    for ws_id, name in lab.items():
        try:
            for a in c.paged(f"/admin/groups/{ws_id}/unusedArtifacts", key="unusedArtifactEntities", api="pbi"):
                unused.append({"workspace": name, **a})
        except ApiError as e:
            print(f"   unusedArtifacts {name}: {str(e)[:150]}")
        try:
            for u in c.paged(f"/admin/groups/{ws_id}/users", api="pbi"):
                users.append({"workspace": name, "user": u.get("emailAddress") or u.get("identifier"),
                              "role": u.get("groupUserAccessRight"), "type": u.get("principalType")})
        except ApiError as e:
            print(f"   users {name}: {str(e)[:150]}")
    write_csv(out / "unused_artifacts.csv", unused)
    write_csv(out / "workspace_users.csv", users)
    admins = {}
    for u in users:
        if u["role"] == "Admin":
            admins.setdefault(u["workspace"], []).append(u["user"])
    for ws, a in admins.items():
        if len(a) == 1:
            print(f"   ⚠ {ws}: un solo admin → {a[0]}")

    events = []
    today = datetime.datetime.now(datetime.timezone.utc).date()
    for d in range(1, args.days + 1):
        day = today - datetime.timedelta(days=d)
        params = {"startDateTime": f"'{day}T00:00:00.000Z'", "endDateTime": f"'{day}T23:59:59.999Z'"}
        try:
            data = c.get("/admin/activityevents", api="pbi", params=params)
            while True:
                events += [e for e in data.get("activityEventEntities", []) if e.get("WorkspaceId") in lab]
                if data.get("lastResultSet") or not data.get("continuationUri"):
                    break
                data = c.get(data["continuationUri"], api="pbi")
        except ApiError as e:
            print(f"   activity {day}: {str(e)[:150]}")
    write_csv(out / "activity_events.csv", [{k: e.get(k) for k in (
        "CreationTime", "Activity", "UserId", "WorkspaceName", "ItemName", "ArtifactName", "ArtifactKind")} for e in events])

    print(f"\nEvidencias en {out}: {len(unused)} sin uso · {len(users)} roles · {len(events)} eventos")


if __name__ == "__main__":
    main()
