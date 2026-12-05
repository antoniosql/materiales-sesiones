"""Policy sets como código: plantillas JSON -> definición del item PolicySet -> activación.

Las plantillas de politicas/*.json tienen el mismo formato que policySet.json (definición Beta del
item). Los valores {{workspace:X}}, {{grupo:X}}, {{etiqueta:X}} y {{agencia:dominio}} se sustituyen
por los IDs reales al desplegar.

Idempotencia: se compara el contenido normalizado de las reglas y solo se escribe si cambia.
Modo 'auto': primero updateDefinition sobre el item; si la API lo rechaza (la preview no es
coherente entre la definición y la API de reglas), se usa la API de reglas (beta) regla a regla.
"""
import base64
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from . import log
from .config import RAIZ
from .http import Cliente, ErrorApi, reintentar

_MARCADOR = re.compile(r"^\{\{(\w+):([^}]+)\}\}$")


# --- Plantillas ----------------------------------------------------------------------------

def _valor(tipo: str, clave: str, cfg: dict, est: dict) -> str:
    try:
        if tipo == "workspace":
            return est["workspaces"][clave]
        if tipo == "grupo":
            return est["grupos"][clave]
        if tipo == "etiqueta":
            return est["etiquetas"][clave]
        if tipo == "agencia":
            return "@" + cfg["agencia"][clave].lstrip("@")
    except KeyError as e:
        raise SystemExit(f"La plantilla usa {{{{{tipo}:{clave}}}}} pero no está desplegado. "
                         "Ejecuta los pasos anteriores.") from e
    raise SystemExit(f"Marcador desconocido en plantilla: {{{{{tipo}:{clave}}}}}")


def resolver_plantilla(ruta: str, cfg: dict, est: dict) -> dict:
    def resolver(v):
        if isinstance(v, dict):
            return {k: resolver(x) for k, x in v.items()}
        if isinstance(v, list):
            return [resolver(x) for x in v]
        if isinstance(v, str) and (m := _MARCADOR.match(v)):
            return _valor(m.group(1), m.group(2), cfg, est)
        return v

    return resolver(json.loads((RAIZ / ruta).read_text(encoding="utf-8")))


def _normalizar(reglas: list) -> str:
    def regla(r):
        condiciones = sorted(
            ({"tipo": c.get("type"), "prop": c.get("targetProperty"),
              "op": (c.get("predicate") or {}).get("operator"),
              "valores": sorted(str(x).lower() for x in (c.get("predicate") or {}).get("values", []))}
             for c in r.get("conditions", [])),
            key=lambda c: (c["prop"] or "", c["op"] or ""))
        return {"nombre": r.get("displayName"), "desc": r.get("description") or "", "politica": r.get("policy"),
                "condiciones": condiciones, "efectos": sorted(e.get("type") for e in r.get("effects", []))}

    return json.dumps(sorted((regla(r) for r in reglas), key=lambda r: r["nombre"] or ""), sort_keys=True)


# --- Item PolicySet ------------------------------------------------------------------------

def asegurar_item(f: Cliente, ws_id: str, nombre: str, ambito: str) -> dict:
    try:
        existentes = f.listar(f"workspaces/{ws_id}/policySets")
    except ErrorApi:
        existentes = f.listar(f"workspaces/{ws_id}/items", params={"type": "PolicySet"})
    item = next((i for i in existentes if i["displayName"] == nombre), None)
    if item is None:
        item = reintentar(
            lambda: f.llamar("POST", f"workspaces/{ws_id}/policySets", json={
                "displayName": nombre,
                "description": "FraSoHome · demo Christmas Power Data Platform 2026",
                "creationPayload": {"scope": {"type": ambito}},
            }),
            que=f"crear {nombre} (el tenant setting de Policies tarda unos minutos en aplicarse)",
            intentos=6, espera=30,
            si=lambda e: e.status in (401, 403) or e.contiene("feature", "disabled", "notenabled", "notavailable"))
        log.cambio(f"policy set creado: {nombre} (ámbito {ambito})")
        if not item or "id" not in item:
            item = next(i for i in f.listar(f"workspaces/{ws_id}/policySets") if i["displayName"] == nombre)
    else:
        log.ok(f"policy set: {nombre}")
    detalle = f.llamar("GET", f"workspaces/{ws_id}/policySets/{item['id']}")
    ambito_real = ((detalle.get("properties") or {}).get("scope") or {}).get("type")
    if ambito_real and ambito_real != ambito:
        raise SystemExit(f"{nombre} existe con ámbito {ambito_real} y la config pide {ambito}. El ámbito no se "
                         "puede cambiar: borra el item o cambia el nombre en config.yaml.")
    return detalle


def estado(f: Cliente, ws_id: str, item_id: str) -> str:
    return ((f.llamar("GET", f"workspaces/{ws_id}/policySets/{item_id}").get("properties") or {})
            .get("status", "Desconocido"))


# --- Reglas: definición del item -----------------------------------------------------------

def _leer_definicion(f: Cliente, ws_id: str, item_id: str) -> dict | None:
    for params in ({"format": "Beta"}, None):
        try:
            r = f.llamar("POST", f"workspaces/{ws_id}/items/{item_id}/getDefinition", params=params)
            parte = next(p for p in r["definition"]["parts"] if p["path"] == "policySet.json")
            return json.loads(base64.b64decode(parte["payload"]).decode("utf-8"))
        except (ErrorApi, KeyError, StopIteration, ValueError):
            continue
    return None


def _escribir_definicion(f: Cliente, ws_id: str, item_id: str, doc: dict) -> None:
    carga = base64.b64encode(json.dumps(doc, ensure_ascii=False).encode("utf-8")).decode("ascii")
    f.llamar("POST", f"workspaces/{ws_id}/items/{item_id}/updateDefinition", json={
        "definition": {"format": "Beta",
                       "parts": [{"path": "policySet.json", "payload": carga, "payloadType": "InlineBase64"}]}})


# --- Reglas: API de reglas (beta) ----------------------------------------------------------

def _aplicar_por_reglas(f: Cliente, ws_id: str, item_id: str, deseadas: list) -> tuple[bool, list]:
    base = f"workspaces/{ws_id}/policySets/{item_id}/policyRules"
    beta = {"beta": "true"}
    actuales = f.listar(base, params=beta)
    por_nombre = {}
    for r in actuales:
        por_nombre.setdefault(r.get("displayName"), []).append(r)

    cambiado, fallidas, conservar = False, [], set()
    # Primero se crean las reglas nuevas o cambiadas y después se borran las viejas, para no dejar
    # huecos con el set activo (una regla R0 borrada antes de tiempo bloquearía toda la capacidad).
    for r in deseadas:
        iguales = [a for a in por_nombre.get(r["displayName"], []) if _normalizar([a]) == _normalizar([r])]
        if iguales:
            conservar.add(iguales[0]["id"])
            log.ok(f"  regla {r['displayName']}")
            continue
        cuerpo = {k: r[k] for k in ("displayName", "description", "policy", "conditions", "effects") if k in r}
        try:
            nueva = f.llamar("POST", base, params=beta, json=cuerpo)
            if nueva and nueva.get("id"):
                conservar.add(nueva["id"])
            cambiado = True
            log.cambio(f"  regla {r['displayName']}")
        except ErrorApi as e:
            fallidas.append(r["displayName"])
            log.error(f"  regla {r['displayName']} rechazada: {e.codigo} {e.mensaje}")
    if fallidas:
        log.aviso("  Conservo la versión anterior de las reglas que han fallado, si existía.")
    for a in f.listar(base, params=beta):
        if a["id"] not in conservar and a.get("displayName") not in fallidas:
            f.llamar("DELETE", f"{base}/{a['id']}", params=beta)
            cambiado = True
            log.cambio(f"  regla eliminada: {a.get('displayName')}")
    return cambiado, fallidas


def aplicar_reglas(f: Cliente, ws_id: str, item: dict, deseado: dict, modo: str) -> tuple[bool, list]:
    """Devuelve (cambiado, reglas_fallidas)."""
    reglas = deseado["policyRules"]
    if modo in ("auto", "definicion"):
        actual = _leer_definicion(f, ws_id, item["id"])
        if actual is not None and _normalizar(actual.get("policyRules", [])) == _normalizar(reglas):
            for r in reglas:
                log.ok(f"  regla {r['displayName']}")
            return False, []
        try:
            _escribir_definicion(f, ws_id, item["id"], deseado)
            for r in reglas:
                log.cambio(f"  regla {r['displayName']}")
            return True, []
        except ErrorApi as e:
            if modo == "definicion":
                raise
            log.aviso(f"  updateDefinition rechazado ({e.codigo}: {e.mensaje[:120]}). Uso la API de reglas.")
    return _aplicar_por_reglas(f, ws_id, item["id"], reglas)


# --- Activación ----------------------------------------------------------------------------

def activar(f: Cliente, ws_id: str, item: dict, ambito: str, cap_id: str, reemplazar: bool,
            cambiado: bool) -> bool:
    nombre = item["displayName"]
    if estado(f, ws_id, item["id"]) == "Active" and not cambiado:
        log.ok(f"{nombre}: activo")
        return False
    params = {"allowReplace": "true" if reemplazar else "false"}
    try:
        if ambito == "Tenant":
            f.llamar("POST", f"admin/workspaces/{ws_id}/policySets/{item['id']}/activate", params=params)
        else:
            f.llamar("POST", f"workspaces/{ws_id}/policySets/{item['id']}/activate", params=params,
                     json={"scopeType": "Capacity", "capacityId": cap_id})
    except ErrorApi as e:
        if e.contiene("alreadyactive"):
            log.ok(f"{nombre}: ya estaba activo. Las reglas cambiadas se aplican sin reactivar; compruébalo en el ensayo.")
            return False
        if e.contiene("activationconflict"):
            raise SystemExit(f"{nombre}: hay otro policy set activo en ese ámbito. Pon FS_POLITICAS_PERMITIR_REEMPLAZO=true "
                             "o desactívalo en el Policies center.") from e
        raise
    log.cambio(f"{nombre}: activado (ámbito {ambito}). Tarda hasta 15 minutos en aplicarse.")
    return True


def desactivar(f: Cliente, ws_id: str, item: dict, ambito: str) -> None:
    nombre = item["displayName"]
    if estado(f, ws_id, item["id"]) != "Active":
        log.ok(f"{nombre}: ya estaba inactivo")
        return
    ruta = (f"admin/workspaces/{ws_id}/policySets/{item['id']}/deactivate" if ambito == "Tenant"
            else f"workspaces/{ws_id}/policySets/{item['id']}/deactivate")
    try:
        f.llamar("POST", ruta)
        log.cambio(f"{nombre}: desactivado. El ámbito vuelve a los valores por defecto en unos 15 minutos.")
    except ErrorApi as e:
        log.error(f"{nombre}: no pude desactivarlo por API ({e.codigo or e.status}). Hazlo en OneLake catalog > "
                  "Govern > Policies, abriendo el set y pulsando Deactivate.")


def marcar_activacion(est: dict, nombre: str) -> None:
    est["politicas"].setdefault(nombre, {})["activado_en"] = datetime.now(timezone.utc).isoformat()


def ruta_plantilla(cfg_set: dict) -> Path:
    return RAIZ / cfg_set["plantilla"]
