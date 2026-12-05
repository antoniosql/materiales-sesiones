"""Lakehouses de la demo y carga de sus tablas Delta en OneLake (sin notebooks ni Spark)."""
from . import log
from .auth import STORAGE
from .datos import GENERADORES
from .http import Cliente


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


def _cargar_tabla(sesion, ws_id: str, lh_id: str, ruta: str, tabla: str, forzar: bool) -> None:
    try:
        from deltalake import DeltaTable, write_deltalake
        from deltalake.exceptions import TableNotFoundError
    except ImportError as e:
        raise SystemExit("Falta la librería deltalake: pip install -r requirements.txt") from e

    uri = f"abfss://{ws_id}@onelake.dfs.fabric.microsoft.com/{lh_id}/{ruta}"
    opciones = {"bearer_token": sesion.token(STORAGE), "use_fabric_endpoint": "true"}
    try:
        filas = DeltaTable(uri, storage_options=opciones).to_pyarrow_dataset().count_rows()
        if not forzar:
            log.ok(f"  tabla {tabla}: {filas} filas")
            return
    except TableNotFoundError:
        pass
    datos = GENERADORES[tabla]()
    write_deltalake(uri, datos, mode="overwrite", schema_mode="overwrite", storage_options=opciones)
    log.cambio(f"  tabla {tabla}: {datos.num_rows} filas cargadas")


def asegurar(f: Cliente, sesion, cfg: dict, est: dict, forzar_datos: bool = False) -> None:
    for d in cfg["lakehouses"]:
        ws_id = est["workspaces"][d["workspace"]]
        lh = _asegurar_lakehouse(f, ws_id, d["nombre"])
        ruta = _ruta_tabla(lh, d["tabla"])
        _cargar_tabla(sesion, ws_id, lh["id"], ruta, d["tabla"], forzar_datos)
        est["lakehouses"][d["nombre"]] = {
            "id": lh["id"], "workspace": d["workspace"], "workspace_id": ws_id,
            "etiqueta": d["etiqueta"], "tabla": d["tabla"], "ruta_tabla": ruta,
        }
