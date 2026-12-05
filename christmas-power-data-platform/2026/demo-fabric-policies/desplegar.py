"""Despliega (o comprueba) todo lo que necesitan las demos de Fabric Policies. Idempotente.

Uso:
    python desplegar.py                     # todos los pasos
    python desplegar.py --solo politicas    # solo un paso (puede repetirse)
    python desplegar.py --desde workspaces  # desde un paso en adelante
    python desplegar.py --sin-activar       # deja los policy sets inactivos
    python desplegar.py --sin-git           # no toca GitHub ni la conexión Git

Pasos: comprobar, identidades, capacidad, tenant, workspaces, datos, etiquetas, politicas, activar, git
"""
import argparse
from datetime import datetime, timedelta, timezone

from fsdemo import etiquetas, git_repo, identidades, lakehouses, log, plataforma, politicas
from fsdemo.auth import FABRIC, GRAPH, Sesion
from fsdemo.config import cargar, guardar_estado, leer_estado
from fsdemo.http import Cliente

PASOS = ["comprobar", "identidades", "capacidad", "tenant", "workspaces", "datos", "etiquetas",
         "politicas", "activar", "git"]


class Contexto:
    def __init__(self, cfg: dict, args):
        self.cfg, self.args = cfg, args
        self.est = leer_estado()
        self.sesion = Sesion(cfg, "admin")
        self.f = Cliente(self.sesion, FABRIC)
        self.g = Cliente(self.sesion, GRAPH)


def paso_comprobar(c: Contexto) -> None:
    yo = c.g.llamar("GET", "me", params={"$select": "id,userPrincipalName,displayName"})
    c.est["ejecutor"] = {"id": yo["id"], "upn": yo["userPrincipalName"]}
    log.ok(f"ejecutor: {yo['displayName']} <{yo['userPrincipalName']}>")
    plataforma.comprobar_admin_fabric(c.f)
    log.ok("el ejecutor es Administrador de Fabric")
    plataforma.resolver_capacidad(c.f, c.cfg, c.est)


def paso_identidades(c: Contexto) -> None:
    identidades.asegurar_usuarios(c.g, c.cfg, c.est, resetear_claves=c.args.resetear_claves)
    identidades.asegurar_grupos(c.g, c.cfg, c.est)
    identidades.asegurar_rol_fabric_admin(c.g, c.cfg, c.est)
    identidades.asegurar_licencias(c.g, c.cfg, c.est)


def paso_capacidad(c: Contexto) -> None:
    plataforma.asegurar_admins_capacidad(c.sesion, c.cfg, c.est)


def paso_tenant(c: Contexto) -> None:
    plataforma.asegurar_tenant_settings(c.f, c.cfg, c.est)


def paso_workspaces(c: Contexto) -> None:
    plataforma.asegurar_workspaces(c.f, c.cfg, c.est)


def paso_datos(c: Contexto) -> None:
    lakehouses.asegurar(c.f, c.sesion, c.cfg, c.est, forzar_datos=c.args.forzar_datos)


def paso_etiquetas(c: Contexto) -> None:
    etiquetas.resolver_ids(c.cfg, c.est)
    etiquetas.aplicar(c.f, c.est)


def paso_politicas(c: Contexto) -> None:
    pc = c.cfg["politicas"]
    ws_id = c.est["workspaces"][pc["workspace"]]
    for s in pc["sets"]:
        deseado = politicas.resolver_plantilla(s["plantilla"], c.cfg, c.est)
        item = politicas.asegurar_item(c.f, ws_id, s["nombre"], s["ambito"])
        cambiado, fallidas = politicas.aplicar_reglas(c.f, ws_id, item, deseado, pc.get("modo", "auto"))
        registro = c.est["politicas"].setdefault(s["nombre"], {})
        registro.update({"id": item["id"], "ambito": s["ambito"], "workspace_id": ws_id,
                         "pendiente_activar": registro.get("pendiente_activar", False) or cambiado,
                         "reglas_fallidas": fallidas})
        if fallidas:
            log.aviso(f"{s['nombre']}: reglas no aplicadas: {', '.join(fallidas)}. Si es E1 (compartición "
                      "externa), la política aún no está disponible en tu tenant: usa el plan B de la demo 3.")


def paso_activar(c: Contexto) -> None:
    if c.args.sin_activar:
        log.info("--sin-activar: los policy sets se quedan como estén.")
        return
    pc = c.cfg["politicas"]
    for s in pc["sets"]:
        reg = c.est["politicas"].get(s["nombre"])
        if not reg:
            log.aviso(f"{s['nombre']}: no está desplegado; ejecuta el paso politicas.")
            continue
        item = {"id": reg["id"], "displayName": s["nombre"]}
        activado = politicas.activar(c.f, reg["workspace_id"], item, s["ambito"], c.est["capacidad"]["id"],
                                     pc.get("permitir_reemplazo", False), reg.get("pendiente_activar", False))
        reg["pendiente_activar"] = False
        if activado:
            politicas.marcar_activacion(c.est, s["nombre"])


def paso_git(c: Contexto) -> None:
    g = c.cfg.get("git") or {}
    if c.args.sin_git or not g.get("habilitado"):
        log.info("Git desactivado (config o --sin-git).")
        return
    if not g.get("propietario"):
        raise SystemExit("Falta FS_GITHUB_PROPIETARIO en .env (o pon FS_GIT_HABILITADO=false / usa --sin-git).")
    token = git_repo.token_github()
    if not token:
        raise SystemExit("Falta el token de GitHub: define GITHUB_TOKEN o inicia sesión con `gh auth login`.")
    gh = git_repo.GitHub(token)
    git_repo.asegurar_repo(gh, g)
    conexion = git_repo.asegurar_conexion_fabric(c.f, g, token)
    ws_id = c.est["workspaces"][c.cfg["politicas"]["workspace"]]
    git_repo.sincronizar_workspace(c.f, ws_id, g, conexion)
    nombre_tenant = next(s["nombre"] for s in c.cfg["politicas"]["sets"] if s["ambito"] == "Tenant")
    git_repo.asegurar_pr(gh, c.cfg, nombre_tenant)


FUNCIONES = {nombre: globals()[f"paso_{nombre}"] for nombre in PASOS}


def resumen(c: Contexto) -> None:
    log.paso("Resumen")
    activaciones = [datetime.fromisoformat(p["activado_en"]) for p in c.est["politicas"].values() if p.get("activado_en")]
    if activaciones:
        listo = max(activaciones) + timedelta(minutes=15)
        hora = listo.astimezone().strftime("%H:%M")
        if listo > datetime.now(timezone.utc):
            log.info(f"Políticas activadas. Espera hasta las {hora} antes de ensayar: tardan hasta 15 min en aplicarse.")
        else:
            log.info("Políticas aplicadas (han pasado más de 15 minutos desde la última activación).")
    log.info("Contraseñas de las personas: .secrets/personas.json (no lo compartas).")
    log.info("Siguiente: python ensayar.py --login   (una vez, en una ventana privada por persona)")
    log.info("           python ensayar.py           (ensayo completo; deja eventos en el audit log)")
    log.info("Después del evento: python desactivar.py")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", help="escenario (por defecto config.yaml)")
    p.add_argument("--env", help="fichero de entorno (por defecto .env)")
    p.add_argument("--solo", action="append", choices=PASOS)
    p.add_argument("--desde", choices=PASOS)
    p.add_argument("--sin-activar", action="store_true")
    p.add_argument("--sin-git", action="store_true")
    p.add_argument("--forzar-datos", action="store_true", help="vuelve a escribir las tablas aunque existan")
    p.add_argument("--resetear-claves", action="store_true", help="genera contraseñas nuevas para las personas")
    args = p.parse_args()

    cfg = cargar(args.config, args.env)
    c = Contexto(cfg, args)
    pasos = args.solo or (PASOS[PASOS.index(args.desde):] if args.desde else PASOS)
    if "comprobar" not in pasos:
        pasos = ["comprobar"] + pasos  # siempre: identidad del ejecutor y capacidad
    try:
        for nombre in pasos:
            log.paso(nombre.capitalize())
            FUNCIONES[nombre](c)
            guardar_estado(c.est)
    finally:
        guardar_estado(c.est)
    resumen(c)


if __name__ == "__main__":
    main()
