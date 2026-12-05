"""Demo 4: repo de GitHub, conexión de FS-Gobierno a Git, commit de los policy sets y PR abierto."""
import base64
import json
import os
import re
import subprocess

import requests

from . import log
from .http import Cliente, ErrorApi

GH = "https://api.github.com"


def token_github() -> str | None:
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


class GitHub:
    def __init__(self, token: str):
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                               "X-GitHub-Api-Version": "2022-11-28"})

    def pedir(self, metodo: str, ruta: str, esperado=(200, 201), **kw):
        r = self.s.request(metodo, GH + ruta, timeout=60, **kw)
        if r.status_code not in esperado:
            raise RuntimeError(f"GitHub {metodo} {ruta} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else {}

    def existe(self, ruta: str) -> bool:
        return self.s.get(GH + ruta, timeout=60).status_code == 200


def asegurar_repo(gh: GitHub, g: dict) -> None:
    propietario, repo = g["propietario"], g["repositorio"]
    if gh.existe(f"/repos/{propietario}/{repo}"):
        log.ok(f"repo GitHub: {propietario}/{repo}")
        return
    yo = gh.pedir("GET", "/user")["login"]
    ruta = "/user/repos" if yo.lower() == propietario.lower() else f"/orgs/{propietario}/repos"
    gh.pedir("POST", ruta, json={"name": repo, "private": True, "auto_init": True,
                                 "description": "Policy-as-code de FraSoHome para Microsoft Fabric"})
    log.cambio(f"repo GitHub creado (privado): {propietario}/{repo}")


def asegurar_conexion_fabric(f: Cliente, g: dict, token: str) -> str:
    if g.get("connection_id"):
        log.ok(f"conexión de Fabric indicada en config: {g['connection_id']}")
        return g["connection_id"]
    nombre = g["conexion_fabric"]
    for c in f.listar("connections"):
        if c.get("displayName") == nombre:
            log.ok(f"conexión de Fabric: {nombre}")
            return c["id"]
    url = f"https://github.com/{g['propietario']}/{g['repositorio']}"
    try:
        c = f.llamar("POST", "connections", json={
            "connectivityType": "ShareableCloud",
            "displayName": nombre,
            "connectionDetails": {
                "type": "GitHubSourceControl",
                "creationMethod": "GitHubSourceControl.Contents",
                "parameters": [{"dataType": "Text", "name": "url", "value": url}],
            },
            "credentialDetails": {"credentials": {"credentialType": "Key", "key": token}},
        })
    except ErrorApi as e:
        raise SystemExit(f"No pude crear la conexión de GitHub en Fabric ({e.codigo}: {e.mensaje}). Créala en "
                         "Fabric > Settings > Manage connections (tipo GitHub, con el PAT) y pon su id en "
                         ".env > FS_FABRIC_CONNECTION_ID.") from e
    log.cambio(f"conexión de Fabric creada: {nombre}")
    return c["id"]


def sincronizar_workspace(f: Cliente, ws_id: str, g: dict, conexion_id: str) -> None:
    estado = f.llamar("GET", f"workspaces/{ws_id}/git/connection").get("gitConnectionState", "NotConnected")
    if estado == "NotConnected":
        f.llamar("POST", f"workspaces/{ws_id}/git/connect", json={
            "gitProviderDetails": {"gitProviderType": "GitHub", "ownerName": g["propietario"],
                                   "repositoryName": g["repositorio"], "branchName": g["rama"],
                                   "directoryName": g["directorio"]},
            "myGitCredentials": {"source": "ConfiguredConnection", "connectionId": conexion_id},
        })
        log.cambio(f"{g['repositorio']}@{g['rama']}{g['directorio']} conectado al workspace")
        estado = "Connected"
    if estado == "Connected":
        r = f.llamar("POST", f"workspaces/{ws_id}/git/initializeConnection",
                     json={"initializationStrategy": "PreferWorkspace"})
        if r.get("requiredAction") == "UpdateFromGit":
            f.llamar("POST", f"workspaces/{ws_id}/git/updateFromGit", json={
                "remoteCommitHash": r.get("remoteCommitHash"), "workspaceHead": r.get("workspaceHead"),
                "conflictResolution": {"conflictResolutionType": "Workspace",
                                       "conflictResolutionPolicy": "PreferWorkspace"},
                "options": {"allowOverrideItems": True}})
            log.cambio("workspace actualizado desde Git (prevalece el workspace en conflictos)")
        log.cambio("conexión Git inicializada")
    else:
        log.ok("workspace conectado a Git")

    s = f.llamar("GET", f"workspaces/{ws_id}/git/status")
    cambios = s.get("changes") or []
    conflictos = [c for c in cambios if c.get("conflictType") not in (None, "None")]
    locales = [c for c in cambios if c.get("workspaceChange") not in (None, "None")]
    if conflictos:
        log.aviso(f"{len(conflictos)} conflicto(s) entre el workspace y Git. Resuélvelos en el panel Source control.")
        return
    if not locales:
        log.ok("Git al día con el workspace")
        return
    f.llamar("POST", f"workspaces/{ws_id}/git/commitToGit", json={
        "mode": "All", "workspaceHead": s.get("workspaceHead"),
        "comment": "Policy sets de FraSoHome (despliegue automático)"})
    log.cambio(f"commit a Git: {len(locales)} item(s)")


def asegurar_pr(gh: GitHub, cfg: dict, nombre_set: str) -> None:
    g = cfg["git"]
    o, r, base = g["propietario"], g["repositorio"], g["rama"]
    rama, titulo = g["pr"]["rama"], g["pr"]["titulo"]
    actual, nuevo = "@" + cfg["agencia"]["dominio"].lstrip("@"), "@" + cfg["agencia"]["dominio_pr"].lstrip("@")

    arbol = gh.pedir("GET", f"/repos/{o}/{r}/git/trees/{base}", params={"recursive": "1"})
    rutas = [t["path"] for t in arbol.get("tree", [])
             if t["path"].endswith("policySet.json") and nombre_set.lower() in t["path"].lower()]
    if not rutas:
        log.aviso(f"Aún no hay {nombre_set}/policySet.json en {o}/{r}@{base}. Vuelve a ejecutar el paso git en un minuto.")
        return
    ruta = rutas[0]

    en_base = gh.pedir("GET", f"/repos/{o}/{r}/contents/{ruta}", params={"ref": base})
    if nuevo.lower() in base64.b64decode(en_base["content"]).decode("utf-8").lower():
        log.aviso(f"{base} ya incluye {nuevo}: el PR se fusionó en un ensayo. Para repetir la demo, revierte ese "
                  "commit en el repo y en FS-Gobierno.")
        return

    if not gh.existe(f"/repos/{o}/{r}/git/ref/heads/{rama}"):
        sha = gh.pedir("GET", f"/repos/{o}/{r}/git/ref/heads/{base}")["object"]["sha"]
        gh.pedir("POST", f"/repos/{o}/{r}/git/refs", json={"ref": f"refs/heads/{rama}", "sha": sha})
        log.cambio(f"rama creada: {rama}")

    fichero = gh.pedir("GET", f"/repos/{o}/{r}/contents/{ruta}", params={"ref": rama})
    texto = base64.b64decode(fichero["content"]).decode("utf-8")
    if nuevo.lower() not in texto.lower():
        texto_nuevo = _añadir_dominio(texto, actual, nuevo)
        if texto_nuevo is None:
            log.aviso(f"No encuentro {actual} en {ruta}. ¿La regla E1 de compartición externa está en el set?")
            return
        gh.pedir("PUT", f"/repos/{o}/{r}/contents/{ruta}", json={
            "message": titulo, "branch": rama, "sha": fichero["sha"],
            "content": base64.b64encode(texto_nuevo.encode("utf-8")).decode("ascii")})
        log.cambio(f"commit en {rama}: {titulo}")

    abiertos = gh.pedir("GET", f"/repos/{o}/{r}/pulls", params={"head": f"{o}:{rama}", "state": "open"})
    if abiertos:
        log.ok(f"PR abierto: {abiertos[0]['html_url']}")
        return
    pr = gh.pedir("POST", f"/repos/{o}/{r}/pulls", json={
        "title": titulo, "head": rama, "base": base,
        "body": (f"La agencia de Oporto empieza a trabajar con Marketing.\n\n"
                 f"- Regla: **E1-marketing-a-agencia** (`{nombre_set}`)\n"
                 f"- Cambio: añade `{nuevo}` a los dominios de destino permitidos\n"
                 f"- Sin cambios en grupos, workspaces ni etiquetas\n\n"
                 f"**Ojo:** fusionar este PR no cambia nada en Fabric. Después de sincronizar FS-Gobierno, "
                 f"un Administrador de Fabric tiene que activar el policy set.")})
    log.cambio(f"PR creado: {pr['html_url']}")


def _añadir_dominio(texto: str, actual: str, nuevo: str) -> str | None:
    """Añade 'nuevo' justo después de 'actual' con un diff de una línea; si no puede, reescribe el JSON."""
    patron = re.compile(r'^([ \t]*)"' + re.escape(actual) + r'"(,?)[ \t]*$', re.M | re.I)
    m = patron.search(texto)
    if m:
        sangria, coma = m.group(1), m.group(2)
        candidato = texto[:m.start()] + f'{sangria}"{actual}",\n{sangria}"{nuevo}"{coma}' + texto[m.end():]
        try:
            json.loads(candidato)
            return candidato
        except ValueError:
            pass
    doc = json.loads(texto)
    tocado = False
    for regla in doc.get("policyRules", []):
        for c in regla.get("conditions", []):
            valores = (c.get("predicate") or {}).get("values", [])
            if c.get("targetProperty") == "externalDataShareRecipient.emailDomain" and actual.lower() in map(str.lower, valores):
                valores.append(nuevo)
                tocado = True
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n" if tocado else None
