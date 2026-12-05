"""Desactiva los policy sets de la demo. Úsalo después del evento para no dejar el tenant restringido.

    python desactivar.py

No borra nada: usuarios, workspaces, datos y policy sets se quedan para el próximo ensayo.
Volver a activarlos: python desplegar.py --solo activar
"""
import argparse

from fsdemo import log, politicas
from fsdemo.auth import FABRIC, Sesion
from fsdemo.config import cargar, leer_estado
from fsdemo.http import Cliente


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", help="escenario (por defecto config.yaml)")
    p.add_argument("--env", help="fichero de entorno (por defecto .env)")
    args = p.parse_args()
    cfg = cargar(args.config, args.env)
    est = leer_estado()
    f = Cliente(Sesion(cfg, "admin"), FABRIC)
    log.paso("Desactivar policy sets")
    for s in cfg["politicas"]["sets"]:
        reg = est["politicas"].get(s["nombre"])
        if not reg:
            log.aviso(f"{s['nombre']}: no está en el estado de despliegue")
            continue
        politicas.desactivar(f, reg["workspace_id"], {"id": reg["id"], "displayName": s["nombre"]}, s["ambito"])


if __name__ == "__main__":
    main()
