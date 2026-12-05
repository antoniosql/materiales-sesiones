"""Capacidad, administradores de capacidad (Azure), tenant settings y workspaces."""
from . import log
from .auth import ARM
from .http import Cliente, ErrorApi, reintentar

API_CAPACIDAD = "2023-11-01"


# --- Capacidad -----------------------------------------------------------------------------

def resolver_capacidad(f: Cliente, cfg: dict, est: dict) -> dict:
    nombre = cfg["capacidad"]["nombre"]
    capacidades = f.listar("capacities")
    cap = next((c for c in capacidades if c.get("displayName", "").lower() == nombre.lower()), None)
    if not cap:
        disponibles = ", ".join(sorted(c.get("displayName", "?") for c in capacidades)) or "ninguna"
        raise SystemExit(f"No veo la capacidad '{nombre}'. Capacidades visibles para ti: {disponibles}")
    if cap.get("state") != "Active":
        raise SystemExit(f"La capacidad '{nombre}' está en estado {cap.get('state')}. Reanúdala antes de desplegar.")
    if not str(cap.get("sku", "")).upper().startswith("F"):
        log.aviso(f"La capacidad tiene SKU {cap.get('sku')}: Fabric Policies necesita una capacidad F.")
    region = cap.get("region", "")
    no_soportadas = {r.lower() for r in cfg["capacidad"].get("regiones_no_soportadas", [])}
    if region.lower() in no_soportadas:
        raise SystemExit(f"La capacidad '{nombre}' está en {region}, una región donde Fabric Policies (preview) "
                         "no está soportado. Usa una capacidad en otra región.")
    est["capacidad"] = {"id": cap["id"], "nombre": cap["displayName"], "region": region, "sku": cap.get("sku")}
    log.ok(f"capacidad {cap['displayName']} · {cap.get('sku')} · {region} · activa")
    return cap


def asegurar_admins_capacidad(sesion, cfg: dict, est: dict) -> None:
    az = cfg["capacidad"].get("azure") or {}
    if not all(az.get(k) for k in ("subscription_id", "resource_group", "nombre_recurso")):
        log.info("Sin datos de Azure en config: no se tocan los administradores de la capacidad.")
        return
    arm = Cliente(sesion, ARM)
    ruta = (f"subscriptions/{az['subscription_id']}/resourceGroups/{az['resource_group']}"
            f"/providers/Microsoft.Fabric/capacities/{az['nombre_recurso']}")
    recurso = arm.llamar("GET", ruta, params={"api-version": API_CAPACIDAD})
    actuales = recurso.get("properties", {}).get("administration", {}).get("members", [])
    deseados = [est["ejecutor"]["upn"]] + [p["upn"] for c, p in est["personas"].items()
                                          if cfg["personas"][c].get("fabric_admin")]
    faltan = [u for u in deseados if u.lower() not in {a.lower() for a in actuales}]
    if not faltan:
        log.ok(f"administradores de capacidad: {', '.join(actuales)}")
        return
    arm.llamar("PATCH", ruta, params={"api-version": API_CAPACIDAD},
               json={"properties": {"administration": {"members": actuales + faltan}}})
    log.cambio(f"administradores de capacidad añadidos: {', '.join(faltan)}")


# --- Tenant settings -----------------------------------------------------------------------

def asegurar_tenant_settings(f: Cliente, cfg: dict, est: dict) -> None:
    ajustes = f.listar("admin/tenantsettings", clave="tenantSettings")
    for d in cfg.get("tenant_settings", []):
        titulo = d["titulo"].strip().lower()
        s = (next((a for a in ajustes if a.get("title", "").strip().lower() == titulo), None)
             or next((a for a in ajustes if titulo in a.get("title", "").lower()), None))
        if not s:
            parecidos = [a["title"] for a in ajustes if titulo.split()[0] in a.get("title", "").lower()][:5]
            log.aviso(f"tenant setting no encontrado: '{d['titulo']}'. Parecidos: {parecidos}")
            continue
        deseados = [{"graphId": est["grupos"][g], "name": g} for g in d.get("grupos", [])]
        actuales = s.get("enabledSecurityGroups") or []
        ids_actuales = {x["graphId"].lower() for x in actuales}
        etiqueta = f"{s['title']} [{s['settingName']}]"
        if s.get("enabled") and (not actuales or all(x["graphId"].lower() in ids_actuales for x in deseados)):
            alcance = "toda la organización" if not actuales else ", ".join(x["name"] for x in actuales)
            log.ok(f"{etiqueta}: activado ({alcance})")
            continue
        cuerpo = {"enabled": True}
        if s.get("canSpecifySecurityGroups") and deseados:
            nuevos = [x for x in deseados if x["graphId"].lower() not in ids_actuales]
            cuerpo["enabledSecurityGroups"] = (actuales + nuevos) if s.get("enabled") else deseados
        if s.get("excludedSecurityGroups"):
            cuerpo["excludedSecurityGroups"] = s["excludedSecurityGroups"]
        f.llamar("POST", f"admin/tenantsettings/{s['settingName']}/update", json=cuerpo)
        grupos = ", ".join(x["name"] for x in cuerpo.get("enabledSecurityGroups", [])) or "toda la organización"
        log.cambio(f"{etiqueta}: activado para {grupos}")


# --- Workspaces ----------------------------------------------------------------------------

def _principal(cfg: dict, est: dict, clave: str) -> dict:
    if clave in est["personas"]:
        return {"id": est["personas"][clave]["id"], "type": "User"}
    if clave in est["grupos"]:
        return {"id": est["grupos"][clave], "type": "Group"}
    raise SystemExit(f"'{clave}' no es una persona ni un grupo de config.yaml")


def asegurar_workspaces(f: Cliente, cfg: dict, est: dict) -> None:
    cap_id = est["capacidad"]["id"]
    existentes = {w["displayName"]: w for w in f.listar("workspaces")}
    for nombre, d in cfg["workspaces"].items():
        w = existentes.get(nombre)
        if not w:
            w = f.llamar("POST", "workspaces", json={
                "displayName": nombre, "description": d.get("descripcion", ""), "capacityId": cap_id})
            log.cambio(f"workspace creado: {nombre}")
        else:
            if str(w.get("capacityId", "")).lower() != cap_id.lower():
                f.llamar("POST", f"workspaces/{w['id']}/assignToCapacity", json={"capacityId": cap_id})
                log.cambio(f"workspace {nombre} asignado a {est['capacidad']['nombre']}")
            else:
                log.ok(f"workspace: {nombre}")
        est["workspaces"][nombre] = w["id"]
        _asegurar_roles(f, cfg, est, w["id"], nombre, d.get("roles", {}))


def _asegurar_roles(f: Cliente, cfg: dict, est: dict, ws_id: str, nombre: str, roles: dict) -> None:
    asignados = {a["principal"]["id"].lower(): a for a in f.listar(f"workspaces/{ws_id}/roleAssignments")}
    for clave, rol in roles.items():
        principal = _principal(cfg, est, clave)
        actual = asignados.get(principal["id"].lower())
        if actual and actual.get("role") == rol:
            continue
        if actual:
            f.llamar("PATCH", f"workspaces/{ws_id}/roleAssignments/{actual['id']}", json={"role": rol})
            log.cambio(f"  {clave}: {actual.get('role')} -> {rol} en {nombre}")
        else:
            reintentar(lambda: f.llamar("POST", f"workspaces/{ws_id}/roleAssignments",
                                        json={"principal": principal, "role": rol}),
                       que=f"rol de {clave} en {nombre} (replicación de Entra)",
                       si=lambda e: e.status in (400, 404) and e.contiene("principal", "notfound", "invalid"))
            log.cambio(f"  {clave}: {rol} en {nombre}")


def comprobar_admin_fabric(f: Cliente) -> None:
    try:
        f.llamar("GET", "admin/tenantsettings")
    except ErrorApi as e:
        if e.status in (401, 403):
            raise SystemExit("La cuenta que despliega no es Administrador de Fabric (o al token le faltan "
                             "scopes). Lo necesita para tenant settings, etiquetas y activar policy sets.")
        raise
