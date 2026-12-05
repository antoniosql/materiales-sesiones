"""Ejecuta las tres demos con la identidad de cada persona y comprueba que pasa lo que dice el guion.

    python ensayar.py --login          # una vez: inicia sesión como cada persona (ventana privada)
    python ensayar.py                  # ensayo completo, con limpieza
    python ensayar.py --demo 3         # solo una demo
    python ensayar.py --pausa          # paso a paso con la frase del guion (plan B en directo)
    python ensayar.py --sin-limpiar    # deja creado lo que se haya permitido

Resultado por paso: OK (coincide con el guion), FALLO (no coincide) o REVISAR (error distinto
a un bloqueo por política, por ejemplo un destinatario que no existe). Los mensajes de error que
devuelve Fabric se guardan en .cache/ensayo-*.json: úsalos para leer el bloqueo tal cual en directo.
"""
import argparse
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Callable

from fsdemo import log
from fsdemo.auth import FABRIC, Sesion
from fsdemo.config import CACHE, cargar, leer_claves, leer_estado, upn
from fsdemo.http import Cliente, ErrorApi

PREFIJO = "ensayo_"


@dataclass
class Ctx:
    cfg: dict
    est: dict
    admin: Cliente
    personas: dict = field(default_factory=dict)
    limpieza: list = field(default_factory=list)


@dataclass
class Prueba:
    id: str
    demo: int
    persona: str
    accion: str
    espera: str               # "permitido" | "bloqueado"
    ejecutar: Callable[[Cliente, Ctx], None]
    dice: str = ""


# --- Acciones ------------------------------------------------------------------------------

def crear_item(workspace: str, tipo: str):
    def accion(c: Cliente, ctx: Ctx) -> None:
        ws = ctx.est["workspaces"][workspace]
        nombre = f"{PREFIJO}{tipo.lower()}_{datetime.now():%H%M%S}"
        r = c.llamar("POST", f"workspaces/{ws}/items", json={"displayName": nombre, "type": tipo})
        item_id = (r or {}).get("id")
        if item_id:
            ctx.limpieza.append((f"borrar {tipo} {nombre}",
                                 lambda: ctx.admin.llamar("DELETE", f"workspaces/{ws}/items/{item_id}")))
    return accion


def editar_descripcion(workspace: str):
    def accion(c: Cliente, ctx: Ctx) -> None:
        ws = ctx.est["workspaces"][workspace]
        original = ctx.admin.llamar("GET", f"workspaces/{ws}").get("description", "")
        c.llamar("PATCH", f"workspaces/{ws}", json={"description": f"{original} · ensayo {datetime.now():%H:%M}"})
        ctx.limpieza.append(("restaurar descripción",
                             lambda: ctx.admin.llamar("PATCH", f"workspaces/{ws}", json={"description": original})))
    return accion


def activar_proteccion_salida(workspace: str):
    def accion(c: Cliente, ctx: Ctx) -> None:
        ws = ctx.est["workspaces"][workspace]
        ruta = f"workspaces/{ws}/networking/communicationPolicy"
        original = c.llamar("GET", ruta)
        c.llamar("PUT", ruta, json={"inbound": original.get("inbound") or {"publicAccessRules": {"defaultAction": "Allow"}},
                                     "outbound": {"publicAccessRules": {"defaultAction": "Deny"}}})
        ctx.limpieza.append(("restaurar red de salida", lambda: ctx.admin.llamar("PUT", ruta, json=original)))
    return accion


def compartir_fuera(lakehouse: str, dominio_clave: str):
    def accion(c: Cliente, ctx: Ctx) -> None:
        lh = ctx.est["lakehouses"][lakehouse]
        ag = ctx.cfg["agencia"]
        destinatario = {"userPrincipalName": f"{ag['destinatario']}@{ag[dominio_clave]}"}
        if dominio_clave == "dominio" and ag.get("tenant_id"):
            destinatario["tenantId"] = ag["tenant_id"]
        base = f"workspaces/{lh['workspace_id']}/items/{lh['id']}/externalDataShares"
        r = c.llamar("POST", base, json={"paths": [lh["ruta_tabla"]], "recipient": destinatario})
        if r and r.get("id"):
            def revocar(share=r["id"]):
                try:
                    ctx.admin.llamar("DELETE", f"{base}/{share}")
                except ErrorApi:
                    ctx.admin.llamar("POST", f"{base}/{share}/revoke")
            ctx.limpieza.append((f"revocar compartición {r['id']}", revocar))
    return accion


PRUEBAS = [
    Prueba("1.1", 1, "marta", "Notebook en FS-Ventas-Prod", "bloqueado", crear_item("FS-Ventas-Prod", "Notebook"),
           "Marta sigue siendo Contributor. No le he quitado ningún rol. Simplemente no está en la lista."),
    Prueba("1.2", 1, "marta", "Notebook en FS-Ecommerce-Sandbox", "permitido", crear_item("FS-Ecommerce-Sandbox", "Notebook"),
           "Misma persona, misma capacidad, otro workspace. La regla R0 hace su trabajo."),
    Prueba("1.3", 1, "david", "Lakehouse en FS-Ventas-Prod", "permitido", crear_item("FS-Ventas-Prod", "Lakehouse")),
    Prueba("1.4", 1, "david", "Eventhouse en FS-Ventas-Prod", "bloqueado", crear_item("FS-Ventas-Prod", "Eventhouse"),
           "Ni siquiera el ingeniero. El Eventhouse no está en la lista de tipos."),
    Prueba("2.1", 2, "marta", "Cambiar la descripción de FS-Ecommerce-Sandbox", "permitido",
           editar_descripcion("FS-Ecommerce-Sandbox")),
    Prueba("2.2", 2, "marta", "Activar la protección de red de salida en FS-Ecommerce-Sandbox", "bloqueado",
           activar_proteccion_salida("FS-Ecommerce-Sandbox"),
           "Marta sigue siendo admin de su workspace. Solo ha perdido los dos interruptores que pueden abrir una vía de salida de datos."),
    Prueba("3.1", 3, "laura", "Compartir LH_Campanas_Marketing con la agencia", "permitido",
           compartir_fuera("LH_Campanas_Marketing", "dominio"),
           "Desde Marketing, por alguien del grupo y hacia la agencia: permitido."),
    Prueba("3.2", 3, "laura", "Compartir LH_Campanas_Marketing con un dominio no autorizado", "bloqueado",
           compartir_fuera("LH_Campanas_Marketing", "dominio_no_autorizado"),
           "Misma persona, mismo workspace, mismos datos. Lo que cambia es el destino, y ese dominio no está en la lista."),
    Prueba("3.3", 3, "laura", "Compartir LH_Campanas_Marketing con la agencia de Oporto (aún no aprobada)", "bloqueado",
           compartir_fuera("LH_Campanas_Marketing", "dominio_pendiente"),
           "La agencia de Oporto empieza a trabajar con nosotros el mes que viene. Hoy, bloqueada: hasta que alguien la añada a la lista."),
]


# --- Motor ---------------------------------------------------------------------------------

def clasificar(e: ErrorApi) -> tuple[str, str]:
    if e.contiene("polic"):
        return "bloqueado", "política"
    if e.status == 403:
        return "bloqueado", "403 (comprueba que el mensaje habla de la política)"
    return "error", f"{e.status} {e.codigo}"


def login(cfg: dict) -> None:
    claves = leer_claves()
    for clave in cfg["personas"]:
        u = upn(cfg, clave)
        log.paso(f"Login de {cfg['personas'][clave]['nombre']} ({u})")
        if clave in claves:
            log.info(f"Contraseña: {claves[clave]['contrasena']}")
        Sesion(cfg, f"persona_{clave}", login_hint=u).token(FABRIC)
        log.ok("sesión guardada")


def comprobar_propagacion(est: dict) -> None:
    ultima = max((datetime.fromisoformat(p["activado_en"]) for p in est["politicas"].values() if p.get("activado_en")),
                 default=None)
    if ultima and datetime.now(timezone.utc) < ultima + timedelta(minutes=15):
        hora = (ultima + timedelta(minutes=15)).astimezone().strftime("%H:%M")
        log.aviso(f"La última activación fue hace menos de 15 minutos: hasta las {hora} los resultados pueden no ser fiables.")


def comprobar_despliegue(cfg: dict, est: dict, pruebas: list) -> None:
    """Antes de ensayar: que el despliegue esté completo y que haya sesión de cada persona que actúa."""
    problemas = []
    faltan_ws = [w for w in cfg["workspaces"] if w not in est["workspaces"]]
    faltan_lh = [d["nombre"] for d in cfg["lakehouses"] if d["nombre"] not in est["lakehouses"]]
    faltan_ps = [s["nombre"] for s in cfg["politicas"]["sets"] if s["nombre"] not in est["politicas"]]
    if faltan_ws:
        problemas.append(f"workspaces sin desplegar: {', '.join(faltan_ws)}  ->  python desplegar.py")
    if faltan_lh:
        problemas.append(f"lakehouses sin desplegar: {', '.join(faltan_lh)}  ->  python desplegar.py --desde datos")
    if faltan_ps:
        problemas.append(f"policy sets sin desplegar: {', '.join(faltan_ps)}  ->  python desplegar.py --desde politicas")
    sin_sesion = [cfg["personas"][c]["nombre"] for c in dict.fromkeys(p.persona for p in pruebas)
                  if not Sesion(cfg, f"persona_{c}", login_hint=upn(cfg, c)).usuario()]
    if sin_sesion:
        problemas.append(f"sin sesión guardada: {', '.join(sin_sesion)}  ->  python ensayar.py --login "
                         "(solo pide login a quien le falte)")
    if problemas:
        raise SystemExit("No se puede ensayar todavía:\n  - " + "\n  - ".join(problemas))


def limpiar_restos(ctx: Ctx) -> None:
    for nombre in ("FS-Ventas-Prod", "FS-Ecommerce-Sandbox"):
        ws = ctx.est["workspaces"].get(nombre)
        if not ws:
            continue
        for it in ctx.admin.listar(f"workspaces/{ws}/items"):
            if it["displayName"].startswith(PREFIJO):
                try:
                    ctx.admin.llamar("DELETE", f"workspaces/{ws}/items/{it['id']}")
                except ErrorApi as e:
                    if e.status == 404:  # item dependiente (SQL endpoint, base KQL) que se borró con su padre
                        continue
                    log.aviso(f"no pude borrar el resto {nombre}/{it['displayName']}: {e.codigo} {e.mensaje}")
                    continue
                log.cambio(f"resto de un ensayo anterior borrado: {nombre}/{it['displayName']} ({it.get('type')})")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", help="escenario (por defecto config.yaml)")
    p.add_argument("--env", help="fichero de entorno (por defecto .env)")
    p.add_argument("--login", action="store_true")
    p.add_argument("--demo", type=int, choices=[1, 2, 3], action="append")
    p.add_argument("--pausa", action="store_true")
    p.add_argument("--sin-limpiar", action="store_true")
    args = p.parse_args()

    cfg = cargar(args.config, args.env)
    if args.login:
        login(cfg)
        return

    est = leer_estado()
    pruebas = [x for x in PRUEBAS if not args.demo or x.demo in args.demo]
    comprobar_despliegue(cfg, est, pruebas)
    ctx = Ctx(cfg, est, Cliente(Sesion(cfg, "admin"), FABRIC))
    for clave in cfg["personas"]:
        ctx.personas[clave] = Cliente(Sesion(cfg, f"persona_{clave}", login_hint=upn(cfg, clave)), FABRIC)

    comprobar_propagacion(est)
    for nombre, reg in est["politicas"].items():
        if reg.get("reglas_fallidas"):
            log.aviso(f"{nombre} tiene reglas sin aplicar ({', '.join(reg['reglas_fallidas'])}): esos pasos fallarán.")
    limpiar_restos(ctx)

    resultados = []
    for prueba in pruebas:
        nombre = cfg["personas"][prueba.persona]["nombre"]
        log.paso(f"Demo {prueba.demo} · {prueba.id} · {nombre}: {prueba.accion}  (esperado: {prueba.espera})")
        if args.pausa:
            if prueba.dice:
                log.info(log.resaltar(f'Dices: "{prueba.dice}"'))
            input("    Enter para ejecutar...")
        cliente = ctx.personas[prueba.persona]
        try:
            prueba.ejecutar(cliente, ctx)
            obtenido, detalle, mensaje = "permitido", "", ""
        except ErrorApi as e:
            obtenido, detalle = clasificar(e)
            mensaje = e.mensaje
        except RuntimeError as e:  # sin sesión de la persona
            raise SystemExit(f"{e}\nEjecuta: python ensayar.py --login") from e

        if obtenido == prueba.espera:
            veredicto = "OK"
            log.ok(f"{obtenido.upper()} {('· ' + detalle) if detalle else ''}")
        elif obtenido == "error":
            veredicto = "REVISAR"
            log.aviso(f"ERROR {detalle}: {mensaje}")
        else:
            veredicto = "FALLO"
            log.error(f"{obtenido.upper()} y el guion espera {prueba.espera.upper()} {detalle}")
        if mensaje:
            log.info(f"Mensaje de Fabric: {mensaje}")
        resultados.append({"id": prueba.id, "demo": prueba.demo, "persona": nombre, "accion": prueba.accion,
                           "esperado": prueba.espera, "obtenido": obtenido, "veredicto": veredicto,
                           "detalle": detalle, "mensaje": mensaje})

    if not args.sin_limpiar and ctx.limpieza:
        log.paso("Limpieza")
        for descripcion, deshacer in reversed(ctx.limpieza):
            try:
                deshacer()
                log.cambio(descripcion)
            except ErrorApi as e:
                if e.status == 404:
                    log.ok(f"{descripcion}: ya no existía")
                else:
                    log.aviso(f"{descripcion}: {e.codigo} {e.mensaje}")

    log.paso("Resultado")
    for r in resultados:
        marca = {"OK": log.ok, "REVISAR": log.aviso, "FALLO": log.error}[r["veredicto"]]
        marca(f"{r['id']} {r['veredicto']:<8} {r['persona']}: {r['accion']}")
    CACHE.mkdir(exist_ok=True)
    salida = CACHE / f"ensayo-{datetime.now():%Y%m%d-%H%M}.json"
    salida.write_text(json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info(f"Detalle y mensajes de bloqueo: {salida}")
    raise SystemExit(0 if all(r["veredicto"] == "OK" for r in resultados) else 1)


if __name__ == "__main__":
    main()
