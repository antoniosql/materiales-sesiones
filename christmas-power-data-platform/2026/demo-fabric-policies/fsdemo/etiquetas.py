"""Etiquetas de sensibilidad de Purview aplicadas a los lakehouses (API de administración de Fabric)."""
import json

from . import log
from .config import CACHE
from .http import Cliente, ErrorApi


def resolver_ids(cfg: dict, est: dict) -> None:
    desde_ps = {}
    ruta = CACHE / "etiquetas.json"
    if ruta.exists():
        desde_ps = json.loads(ruta.read_text(encoding="utf-8-sig"))
    for nombre, guid in (cfg.get("etiquetas") or {}).items():
        valor = guid or desde_ps.get(nombre)
        if not valor:
            raise SystemExit(f"No tengo el GUID de la etiqueta '{nombre}'. Ejecuta 00-etiquetas.ps1 "
                             "o pon el GUID en .env (FS_ETIQUETA_<NOMBRE>_ID).")
        est["etiquetas"][nombre] = valor
        log.ok(f"etiqueta {nombre}: {valor}")


def aplicar(f: Cliente, est: dict) -> None:
    for nombre, lh in est["lakehouses"].items():
        deseada = est["etiquetas"][lh["etiqueta"]]
        item = f.llamar("GET", f"workspaces/{lh['workspace_id']}/items/{lh['id']}")
        actual = (item.get("sensitivityLabel") or {}).get("id")
        if actual is None and "sensitivityLabel" not in item:
            actual = est["etiquetas_aplicadas"].get(lh["id"])
        if actual and actual.lower() == deseada.lower():
            log.ok(f"{nombre}: etiqueta {lh['etiqueta']}")
            continue
        try:
            f.llamar("POST", "admin/items/bulkSetLabels",
                     json={"items": [{"id": lh["id"], "type": "Lakehouse"}], "labelId": deseada})
        except ErrorApi as e:
            log.error(f"{nombre}: no pude aplicar {lh['etiqueta']} ({e.codigo}: {e.mensaje}). "
                      "¿Está publicada la etiqueta para tu usuario? La publicación puede tardar hasta 24 h.")
            continue
        est["etiquetas_aplicadas"][lh["id"]] = deseada
        log.cambio(f"{nombre}: etiqueta {lh['etiqueta']} aplicada")
