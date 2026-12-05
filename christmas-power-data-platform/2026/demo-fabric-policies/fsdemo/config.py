"""Carga de .env + config.yaml, estado (.cache/estado.json) y secretos (.secrets/personas.json).

config.yaml describe el escenario de la demo y toma de .env (o del entorno) lo que depende del
tenant: ${VAR} es obligatoria y ${VAR:-defecto} opcional.
"""
import json
import os
import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / ".cache"
SECRETOS = RAIZ / ".secrets"
RUTA_ESTADO = CACHE / "estado.json"
RUTA_CLAVES = SECRETOS / "personas.json"

_VARIABLE = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")


def cargar_env(ruta: str | Path | None = None) -> None:
    """Lee un fichero .env (KEY=valor) sin pisar las variables que ya existen en el entorno."""
    if ruta and not Path(ruta).exists():
        raise SystemExit(f"No encuentro el fichero de entorno {ruta}.")
    ruta = Path(ruta) if ruta else RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.removeprefix("export ").split("=", 1)
        clave, valor = clave.strip(), valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
            valor = valor[1:-1]
        else:
            valor = re.sub(r"\s+#.*$", "", valor)  # comentario al final de la línea
        previo = os.environ.get(clave)
        if previo is None:
            os.environ[clave] = valor
        elif previo != valor and clave != "GITHUB_TOKEN":
            print(f"  ! {clave}: uso '{previo}' (variable del entorno) en vez de '{valor}' ({ruta.name}). "
                  f"Para usar la del fichero: Remove-Item Env:{clave}  (o abre un terminal nuevo)")


def _interpolar(v, faltan: set):
    if isinstance(v, dict):
        return {k: _interpolar(x, faltan) for k, x in v.items()}
    if isinstance(v, list):
        return [_interpolar(x, faltan) for x in v]
    if not isinstance(v, str) or "${" not in v:
        return v

    def sustituir(m: re.Match) -> str:
        nombre, defecto = m.group(1), m.group(2)
        valor = os.environ.get(nombre, "")
        if valor:
            return valor
        if defecto is None:
            faltan.add(nombre)
        return defecto or ""

    texto = _VARIABLE.sub(sustituir, v)
    if _VARIABLE.fullmatch(v):  # valor completo: respeta el tipo (true/false, números)
        tipado = yaml.safe_load(texto) if texto else ""
        return tipado if isinstance(tipado, (bool, int, float)) else texto
    return texto


def cargar(ruta: str | None = None, env: str | None = None) -> dict:
    cargar_env(env or os.environ.get("FS_ENV_FILE"))
    ruta = Path(ruta) if ruta else RAIZ / "config.yaml"
    if not ruta.exists():
        raise SystemExit(f"No encuentro {ruta}.")
    with ruta.open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    faltan: set = set()
    cfg = _interpolar(cfg, faltan)
    if faltan:
        raise SystemExit(f"Faltan variables de entorno: {', '.join(sorted(faltan))}. "
                         "Copia .env.example a .env y rellénalas.")
    return cfg


def upn(cfg: dict, persona: str) -> str:
    return f'{cfg["personas"][persona]["upn"]}@{cfg["tenant"]["dominio"]}'


def _leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def _escribir_json(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")


def leer_estado() -> dict:
    est = _leer_json(RUTA_ESTADO)
    for clave in ("personas", "grupos", "workspaces", "lakehouses", "politicas"):
        est.setdefault(clave, {})
    return est


def guardar_estado(est: dict) -> None:
    _escribir_json(RUTA_ESTADO, est)


def leer_claves() -> dict:
    return _leer_json(RUTA_CLAVES)


def guardar_claves(claves: dict) -> None:
    _escribir_json(RUTA_CLAVES, claves)
