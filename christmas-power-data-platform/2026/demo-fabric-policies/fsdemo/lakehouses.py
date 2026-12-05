"""Lakehouses de la demo y carga de sus tablas Delta (sin notebooks, sin Spark y sin librerías nativas de Delta).

La tabla se genera como Parquet con pyarrow, se sube a Files/ del lakehouse con la API REST de OneLake
(compatible con ADLS Gen2) y Fabric la convierte en tabla Delta con la API "Load table".
Así no hace falta la librería deltalake, cuya DLL bloquea Smart App Control en Windows.
"""
import pyarrow as pa
import pyarrow.parquet as pq
import requests

from . import log
from .auth import STORAGE
from .datos import GENERADORES
from .http import Cliente, ErrorApi

ONELAKE = "https://onelake.dfs.fabric.microsoft.com"
CARPETA = "Files/fsdemo"


def _asegurar_lakehouse(f: Cliente, ws_id: str, nombre: str) -> dict:
    existentes = {l["displayName"]: l for l in f.listar(f"workspaces/{ws_id}/lakehouses")}
    if nombre in existentes:
        log.ok(f"lakehouse: {nombre}")
        lh = existentes[nombre]
    else:
        lh = f.llamar("POST", f"workspaces/{ws_id}/lakehouses", json={"displayName": nombre})
        log.cambio(f"lakehouse creado: {nombre}")
        if not lh or "id" not in lh:
            lh = {l["displayName"]: l for l in f.listar(f"workspaces/{ws_id}/lakehouses")}[nombre]
    return f.llamar("GET", f"workspaces/{ws_id}/lakehouses/{lh['id']}")


def _ruta_tabla(lh: dict, tabla: str) -> str:
    esquema = (lh.get("properties") or {}).get("defaultSchema")
    return f"Tables/{esquema}/{tabla}" if esquema else f"Tables/{tabla}"


class _OneLake:
    """Lo justo de la API DFS de OneLake: comprobar una ruta y subir un fichero."""

    def __init__(self, sesion, ws_id: str, lh_id: str):
        self.base = f"{ONELAKE}/{ws_id}/{lh_id}"
        self.sesion = sesion
        self.http = requests.Session()

    def _cab(self, extra: dict | None = None) -> dict:
        return {"Authorization": f"Bearer {self.sesion.token(STORAGE)}", "x-ms-version": "2023-11-03", **(extra or {})}

    def _comprobar(self, r: requests.Response, que: str) -> None:
        if r.status_code >= 400:
            raise ErrorApi(r.status_code, {"message": r.text[:500] or r.reason}, que, r.url)

    def existe(self, ruta: str) -> bool:
        r = self.http.head(f"{self.base}/{ruta}", headers=self._cab(), timeout=60)
        if r.status_code == 404:
            return False
        self._comprobar(r, "HEAD")
        return True

    def subir(self, ruta: str, datos: bytes) -> None:
        url = f"{self.base}/{ruta}"
        self._comprobar(self.http.put(url, params={"resource": "file"}, headers=self._cab(), timeout=60), "PUT")
        self._comprobar(self.http.patch(url, params={"action": "append", "position": 0}, data=datos,
                                        headers=self._cab({"Content-Type": "application/octet-stream"}),
                                        timeout=300), "PATCH append")
        self._comprobar(self.http.patch(url, params={"action": "flush", "position": len(datos)},
                                        headers=self._cab(), timeout=60), "PATCH flush")


def _parquet(tabla: pa.Table) -> bytes:
    destino = pa.BufferOutputStream()
    pq.write_table(tabla, destino)
    return destino.getvalue().to_pybytes()


def _cargar_tabla(f: Cliente, sesion, ws_id: str, lh_id: str, ruta: str, tabla: str, forzar: bool) -> None:
    onelake = _OneLake(sesion, ws_id, lh_id)
    if onelake.existe(f"{ruta}/_delta_log") and not forzar:
        log.ok(f"  tabla {tabla}: ya existe")
        return
    datos = GENERADORES[tabla]()
    fichero = f"{CARPETA}/{tabla}.parquet"
    onelake.subir(fichero, _parquet(datos))
    try:
        f.llamar("POST", f"workspaces/{ws_id}/lakehouses/{lh_id}/tables/{tabla}/load", json={
            "relativePath": fichero, "pathType": "File", "mode": "Overwrite",
            "formatOptions": {"format": "Parquet"}})
    except ErrorApi as e:
        if "/" in ruta.removeprefix("Tables/"):
            raise SystemExit(f"El lakehouse tiene esquemas habilitados y la API Load table no los admite "
                             f"({e.codigo}: {e.mensaje}). Bórralo y vuelve a desplegar: se crea sin esquemas.") from e
        raise
    log.cambio(f"  tabla {tabla}: {datos.num_rows} filas cargadas (desde {fichero})")


def asegurar(f: Cliente, sesion, cfg: dict, est: dict, forzar_datos: bool = False) -> None:
    for d in cfg["lakehouses"]:
        ws_id = est["workspaces"][d["workspace"]]
        lh = _asegurar_lakehouse(f, ws_id, d["nombre"])
        ruta = _ruta_tabla(lh, d["tabla"])
        _cargar_tabla(f, sesion, ws_id, lh["id"], ruta, d["tabla"], forzar_datos)
        est["lakehouses"][d["nombre"]] = {
            "id": lh["id"], "workspace": d["workspace"], "workspace_id": ws_id,
            "tabla": d["tabla"], "ruta_tabla": ruta,
        }
