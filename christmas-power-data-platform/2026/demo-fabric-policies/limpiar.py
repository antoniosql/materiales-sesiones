"""Borra todo lo que crea desplegar.py. Por defecto solo enseña el plan; para borrar hay que confirmar.

    python limpiar.py                 # plan: qué se borraría (no toca nada)
    python limpiar.py --confirmar     # borra (pide escribir el dominio del tenant)
    python limpiar.py --confirmar --si            # sin pregunta (para scripts)
    python limpiar.py --confirmar --conservar-identidades   # deja usuarios y grupos

Busca los recursos por nombre (config.yaml + .env), no solo en .cache/estado.json, así que también
limpia despliegues a medias. Orden: policy sets -> workspaces (con sus lakehouses y policy sets)
-> admins de capacidad -> grupos -> usuarios -> ficheros locales.

No revierte los tenant settings: no se guarda cómo estaban antes y pueden afectar a otros usuarios.
Usuarios y grupos se borran también de la papelera de Entra, para poder volver a desplegar con los mismos nombres.
"""
import argparse

from fsdemo import log, politicas
from fsdemo.auth import ARM, FABRIC, GRAPH, Sesion
from fsdemo.config import CACHE, RUTA_CLAVES, RUTA_ESTADO, cargar, leer_estado, upn
from fsdemo.http import Cliente, ErrorApi
from fsdemo.plataforma import API_CAPACIDAD


class Limpieza:
    def __init__(self, cfg: dict, args):
        self.cfg, self.args = cfg, args
        self.borrar = args.confirmar
        self.est = leer_estado()
        self.sesion = Sesion(cfg, "admin")
        self.f = Cliente(self.sesion, FABRIC)
        self.g = Cliente(self.sesion, GRAPH)
        self.errores = 0

    def hacer(self, descripcion: str, accion) -> None:
        if not self.borrar:
            log.info(f"- {descripcion}")
            return
        try:
            accion()
            log.cambio(descripcion)
        except ErrorApi as e:
            if e.status == 404:
                log.ok(f"{descripcion}: ya no existía")
                return
            self.errores += 1
            log.error(f"{descripcion}: {e.codigo or e.status} {e.mensaje}")

    # --- Fabric -------------------------------------------------------------------------------

    def workspaces(self) -> dict:
        nombres = set(self.cfg["workspaces"])
        return {w["displayName"]: w["id"] for w in self.f.listar("workspaces") if w["displayName"] in nombres}

    def policy_sets(self, ws: dict) -> None:
        pc = self.cfg["politicas"]
        ws_id = ws.get(pc["workspace"])
        if not ws_id:
            return
        try:
            existentes = {i["displayName"]: i for i in self.f.listar(f"workspaces/{ws_id}/policySets")}
        except ErrorApi:
            existentes = {i["displayName"]: i for i in self.f.listar(f"workspaces/{ws_id}/items",
                                                                      params={"type": "PolicySet"})}
        for s in pc["sets"]:
            item = existentes.get(s["nombre"])
            if item:
                self.hacer(f"desactivar policy set {s['nombre']}",
                           lambda item=item, s=s: politicas.desactivar(self.f, ws_id, item, s["ambito"]))

    def borrar_workspaces(self, ws: dict) -> None:
        for nombre, ws_id in ws.items():
            self.hacer(f"borrar workspace {nombre} (con sus lakehouses y policy sets)",
                       lambda ws_id=ws_id: self.f.llamar("DELETE", f"workspaces/{ws_id}"))

    # --- Entra y Azure ------------------------------------------------------------------------

    def admins_capacidad(self, upns: list[str]) -> None:
        az = self.cfg["capacidad"].get("azure") or {}
        if not all(az.get(k) for k in ("subscription_id", "resource_group", "nombre_recurso")):
            return
        arm = Cliente(self.sesion, ARM)
        ruta = (f"subscriptions/{az['subscription_id']}/resourceGroups/{az['resource_group']}"
                f"/providers/Microsoft.Fabric/capacities/{az['nombre_recurso']}")
        actuales = (arm.llamar("GET", ruta, params={"api-version": API_CAPACIDAD})
                    .get("properties", {}).get("administration", {}).get("members", []))
        quitar = {u.lower() for u in upns}
        quedan = [a for a in actuales if a.lower() not in quitar]
        if len(quedan) != len(actuales):
            self.hacer(f"quitar de admins de la capacidad: {', '.join(a for a in actuales if a.lower() in quitar)}",
                       lambda: arm.llamar("PATCH", ruta, params={"api-version": API_CAPACIDAD},
                                          json={"properties": {"administration": {"members": quedan}}}))

    def _purgar(self, objeto_id: str) -> None:
        try:
            self.g.llamar("DELETE", f"directory/deletedItems/{objeto_id}")
        except ErrorApi as e:
            if e.status != 404:
                log.aviso(f"  no pude vaciarlo de la papelera de Entra ({e.codigo or e.status}); "
                          "hazlo en Entra > Usuarios/Grupos eliminados")

    def grupos(self) -> None:
        for nombre in self.cfg["grupos"]:
            for grp in self.g.llamar("GET", "groups", params={"$filter": f"displayName eq '{nombre}'",
                                                              "$select": "id"}).get("value", []):
                def borrar(gid=grp["id"]):
                    self.g.llamar("DELETE", f"groups/{gid}")
                    self._purgar(gid)
                self.hacer(f"borrar grupo {nombre}", borrar)

    def usuarios(self) -> list[str]:
        encontrados = []
        for clave in self.cfg["personas"]:
            u_upn = upn(self.cfg, clave)
            try:
                u = self.g.llamar("GET", f"users/{u_upn}", params={"$select": "id"})
            except ErrorApi as e:
                if e.status == 404:
                    continue
                raise
            encontrados.append(u_upn)

            def borrar(uid=u["id"]):
                self.g.llamar("DELETE", f"users/{uid}")
                self._purgar(uid)
            self.hacer(f"borrar usuario {u_upn}", borrar)
        return encontrados

    # --- Local --------------------------------------------------------------------------------

    def locales(self) -> None:
        ficheros = [RUTA_ESTADO, RUTA_CLAVES, *CACHE.glob("msal_persona_*.json"), *CACHE.glob("ensayo-*.json")]
        for ruta in [r for r in ficheros if r.exists()]:
            self.hacer(f"borrar {ruta.relative_to(CACHE.parent)}", ruta.unlink)
        log.info("Se conserva .cache/msal_admin.json (tu sesión) y .env.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", help="escenario (por defecto config.yaml)")
    p.add_argument("--env", help="fichero de entorno (por defecto .env)")
    p.add_argument("--confirmar", action="store_true", help="borra de verdad (sin esto solo enseña el plan)")
    p.add_argument("--si", action="store_true", help="no pide confirmación interactiva")
    p.add_argument("--conservar-identidades", action="store_true", help="no borra usuarios ni grupos")
    args = p.parse_args()

    cfg = cargar(args.config, args.env)
    dominio = cfg["tenant"]["dominio"]
    lim = Limpieza(cfg, args)
    yo = lim.g.llamar("GET", "me", params={"$select": "userPrincipalName"})["userPrincipalName"]

    if args.confirmar and not args.si:
        log.paso(f"Vas a BORRAR los recursos de la demo en {dominio} (sesión: {yo})")
        log.info(f"Workspaces: {', '.join(cfg['workspaces'])}")
        if not args.conservar_identidades:
            log.info(f"Usuarios: {', '.join(upn(cfg, c) for c in cfg['personas'])} · grupos: {', '.join(cfg['grupos'])}")
        if input(f"    Escribe el dominio del tenant ({dominio}) para continuar: ").strip().lower() != dominio.lower():
            raise SystemExit("Cancelado: no se ha borrado nada.")

    log.paso("Plan de limpieza (no se borra nada: añade --confirmar)" if not args.confirmar else "Limpieza")
    ws = lim.workspaces()
    lim.policy_sets(ws)
    lim.borrar_workspaces(ws)
    if args.conservar_identidades:
        log.info("Usuarios y grupos: se quedan (--conservar-identidades)")
    else:
        admins = [upn(cfg, c) for c, d in cfg["personas"].items() if d.get("fabric_admin")]
        lim.admins_capacidad(admins)
        lim.grupos()
        lim.usuarios()
    lim.locales()

    log.paso("Resultado")
    log.info("Los tenant settings no se tocan: revísalos en el portal de administración si quieres revertirlos.")
    if not args.confirmar:
        log.info("Esto era el plan. Para borrar: python limpiar.py --confirmar")
    elif lim.errores:
        log.aviso(f"{lim.errores} acción(es) fallaron; revisa los mensajes. Puedes volver a ejecutarlo.")
        raise SystemExit(1)
    else:
        log.ok("Limpieza terminada. Para volver a montar la demo: python desplegar.py")


if __name__ == "__main__":
    main()
