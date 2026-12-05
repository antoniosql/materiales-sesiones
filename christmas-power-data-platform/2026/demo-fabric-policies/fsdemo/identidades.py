"""Usuarios, grupos, rol de Administrador de Fabric y licencia Fabric (Free) con Microsoft Graph."""
import secrets
import string

from . import log
from .config import guardar_claves, leer_claves, upn
from .http import Cliente, ErrorApi


def _clave_aleatoria() -> str:
    simbolos = "!#%*-_+="
    base = string.ascii_letters + string.digits + simbolos
    while True:
        clave = "".join(secrets.choice(base) for _ in range(20))
        if (any(c.islower() for c in clave) and any(c.isupper() for c in clave)
                and any(c.isdigit() for c in clave) and any(c in simbolos for c in clave)):
            return clave


def _get_opcional(g: Cliente, ruta: str, params=None):
    try:
        return g.llamar("GET", ruta, params=params)
    except ErrorApi as e:
        if e.status == 404:
            return None
        raise


def asegurar_usuarios(g: Cliente, cfg: dict, est: dict, resetear_claves: bool = False) -> None:
    claves = leer_claves()
    ubicacion = cfg["tenant"].get("ubicacion_uso", "ES")
    for clave, p in cfg["personas"].items():
        nombre_upn = upn(cfg, clave)
        u = _get_opcional(g, f"users/{nombre_upn}", {"$select": "id,userPrincipalName,displayName,usageLocation,jobTitle"})
        if u is None:
            contrasena = _clave_aleatoria()
            u = g.llamar("POST", "users", json={
                "accountEnabled": True,
                "displayName": p["nombre"],
                "mailNickname": p["upn"].replace(".", ""),
                "userPrincipalName": nombre_upn,
                "jobTitle": p.get("puesto", ""),
                "usageLocation": ubicacion,
                "passwordProfile": {"password": contrasena, "forceChangePasswordNextSignIn": False},
            })
            claves[clave] = {"upn": nombre_upn, "contrasena": contrasena}
            log.cambio(f"usuario creado: {nombre_upn}")
        else:
            cambios = {}
            if u.get("usageLocation") != ubicacion:
                cambios["usageLocation"] = ubicacion
            if u.get("displayName") != p["nombre"]:
                cambios["displayName"] = p["nombre"]
            if resetear_claves:
                contrasena = _clave_aleatoria()
                cambios["passwordProfile"] = {"password": contrasena, "forceChangePasswordNextSignIn": False}
                claves[clave] = {"upn": nombre_upn, "contrasena": contrasena}
            if cambios:
                g.llamar("PATCH", f"users/{u['id']}", json=cambios)
                log.cambio(f"usuario actualizado: {nombre_upn} ({', '.join(cambios)})")
            else:
                log.ok(f"usuario: {nombre_upn}")
        est["personas"][clave] = {"id": u["id"], "upn": nombre_upn}
    guardar_claves(claves)


def asegurar_grupos(g: Cliente, cfg: dict, est: dict) -> None:
    for nombre, d in cfg["grupos"].items():
        encontrados = g.llamar("GET", "groups", params={
            "$filter": f"displayName eq '{nombre}'", "$select": "id,displayName"}).get("value", [])
        if encontrados:
            grupo = encontrados[0]
            log.ok(f"grupo: {nombre}")
        else:
            grupo = g.llamar("POST", "groups", json={
                "displayName": nombre,
                "mailEnabled": False,
                "mailNickname": nombre.replace("-", ""),
                "securityEnabled": True,
                "description": "Demo Fabric Policies · FraSoHome",
            })
            log.cambio(f"grupo creado: {nombre}")
        est["grupos"][nombre] = grupo["id"]

        miembros = {m["id"] for m in g.listar(f"groups/{grupo['id']}/members", params={"$select": "id"})}
        deseados = {est["personas"][p]["id"]: est["personas"][p]["upn"] for p in d.get("miembros", [])}
        if d.get("incluir_ejecutor"):
            deseados[est["ejecutor"]["id"]] = est["ejecutor"]["upn"]
        for uid, nombre_upn in deseados.items():
            if uid in miembros:
                continue
            g.llamar("POST", f"groups/{grupo['id']}/members/$ref",
                     json={"@odata.id": f"https://graph.microsoft.com/v1.0/directoryObjects/{uid}"})
            log.cambio(f"  {nombre_upn} añadido a {nombre}")


def asegurar_rol_fabric_admin(g: Cliente, cfg: dict, est: dict) -> None:
    admins = [p for p, d in cfg["personas"].items() if d.get("fabric_admin")]
    if not admins:
        return
    try:
        defs = g.llamar("GET", "roleManagement/directory/roleDefinitions",
                        params={"$filter": "displayName eq 'Fabric Administrator'"}).get("value", [])
        if not defs:
            log.aviso("No encuentro el rol 'Fabric Administrator' en Entra; asígnalo a mano.")
            return
        rol_id = defs[0]["id"]
        for p in admins:
            uid = est["personas"][p]["id"]
            existentes = g.llamar("GET", "roleManagement/directory/roleAssignments", params={
                "$filter": f"principalId eq '{uid}' and roleDefinitionId eq '{rol_id}'"}).get("value", [])
            if existentes:
                log.ok(f"rol Fabric Administrator: {est['personas'][p]['upn']}")
                continue
            g.llamar("POST", "roleManagement/directory/roleAssignments",
                     json={"principalId": uid, "roleDefinitionId": rol_id, "directoryScopeId": "/"})
            log.cambio(f"rol Fabric Administrator asignado a {est['personas'][p]['upn']}")
    except ErrorApi as e:
        log.aviso(f"No pude asignar el rol Fabric Administrator ({e.codigo or e.status}). "
                  "Hazlo en Entra > Roles o registra una app con RoleManagement.ReadWrite.Directory (README).")


def asegurar_licencias(g: Cliente, cfg: dict, est: dict) -> None:
    sku_nombre = cfg["tenant"].get("licencia_sku")
    if not sku_nombre:
        return
    skus = g.llamar("GET", "subscribedSkus").get("value", [])
    sku = next((s for s in skus if s.get("skuPartNumber") == sku_nombre), None)
    if not sku:
        log.aviso(f"El tenant no tiene la licencia {sku_nombre}. Las personas obtendrán Fabric (Free) "
                  "al entrar por primera vez en app.fabric.microsoft.com si el registro automático está permitido.")
        return
    for clave, p in est["personas"].items():
        u = g.llamar("GET", f"users/{p['id']}", params={"$select": "assignedLicenses"})
        if any(l["skuId"] == sku["skuId"] for l in u.get("assignedLicenses", [])):
            log.ok(f"licencia {sku_nombre}: {p['upn']}")
            continue
        try:
            g.llamar("POST", f"users/{p['id']}/assignLicense",
                     json={"addLicenses": [{"skuId": sku["skuId"], "disabledPlans": []}], "removeLicenses": []})
            log.cambio(f"licencia {sku_nombre} asignada a {p['upn']}")
        except ErrorApi as e:
            log.aviso(f"No pude asignar {sku_nombre} a {p['upn']}: {e.mensaje}")
