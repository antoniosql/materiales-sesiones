"""Actividad diaria de los usuarios de prueba: abren SOLO los informes "vivos" del lab.

Así el registro de actividad, los usuarios activos y la Chargeback app por usuario son reales, y los
artefactos "muertos" (copias de Tiendas/Ecommerce, modelos P1) aparecen sin uso.

Primera vez, una por usuario (abre un navegador visible para iniciar sesión; no se guardan contraseñas,
solo la sesión del navegador en .auth/<usuario>):
    python 03_activity_playwright.py --login laura

Ejecución diaria (termina sola; prográmala con el Programador de tareas, ver README):
    python 03_activity_playwright.py
    python 03_activity_playwright.py --headed      # para ver qué hace
"""
from __future__ import annotations

import argparse
import datetime
import pathlib
import sys

from playwright.sync_api import sync_playwright

from fabric_api import load_config

HERE = pathlib.Path(__file__).resolve().parent
AUTH = HERE / ".auth"
LOG = HERE / "activity.log"


def login(user: str) -> None:
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(AUTH / user), headless=False)
        page = ctx.new_page()
        page.goto("https://app.fabric.microsoft.com/home")
        input(f"Inicia sesión como '{user}' en la ventana del navegador y pulsa Enter aquí cuando veas la home… ")
        ctx.close()
    print(f"Sesión de {user} guardada en {AUTH / user}")


def visit_all(cfg: dict, headed: bool) -> int:
    pw_cfg = cfg["playwright"]
    wait_ms = int(pw_cfg.get("seconds_per_report", 25)) * 1000
    errors = 0
    with sync_playwright() as p, LOG.open("a", encoding="utf-8") as log:
        for user, urls in pw_cfg["reports"].items():
            profile = AUTH / user
            if not profile.exists():
                print(f"!! {user}: sin sesión guardada. Ejecuta --login {user}")
                errors += 1
                continue
            ctx = p.chromium.launch_persistent_context(str(profile), headless=not headed)
            page = ctx.new_page()
            for url in urls:
                if url.startswith("<"):
                    print(f"   {user}: URL sin rellenar en config.json, salto")
                    continue
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(wait_ms)
                ok = "login.microsoftonline.com" not in page.url
                status = "OK" if ok else "SESIÓN CADUCADA (vuelve a hacer --login)"
                errors += 0 if ok else 1
                line = f"{datetime.datetime.now().isoformat(timespec='seconds')}\t{user}\t{status}\t{url}"
                print("  ", line)
                log.write(line + "\n")
            ctx.close()
    return errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--login", metavar="USUARIO")
    ap.add_argument("--headed", action="store_true")
    args = ap.parse_args()
    if args.login:
        login(args.login)
        return
    sys.exit(1 if visit_all(load_config(args.config), args.headed) else 0)


if __name__ == "__main__":
    main()
