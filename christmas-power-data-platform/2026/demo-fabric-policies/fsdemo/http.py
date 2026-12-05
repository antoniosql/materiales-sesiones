"""Cliente REST mínimo: reintentos con Retry-After, operaciones largas (LRO) y paginación."""
import time

import requests

from .auth import ARM, FABRIC, GRAPH, Sesion

BASES = {
    FABRIC: "https://api.fabric.microsoft.com/v1",
    GRAPH: "https://graph.microsoft.com/v1.0",
    ARM: "https://management.azure.com",
}


class ErrorApi(Exception):
    def __init__(self, status: int, cuerpo, metodo: str, url: str):
        self.status = status
        self.cuerpo = cuerpo if isinstance(cuerpo, dict) else {"texto": str(cuerpo)[:800]}
        anidado = self.cuerpo.get("error") if isinstance(self.cuerpo.get("error"), dict) else {}
        self.codigo = str(self.cuerpo.get("errorCode") or anidado.get("code") or "")
        self.mensaje = str(self.cuerpo.get("message") or anidado.get("message") or self.cuerpo.get("texto", ""))
        super().__init__(f"{metodo} {url} -> {status} {self.codigo}: {self.mensaje}")

    def contiene(self, *textos: str) -> bool:
        base = f"{self.codigo} {self.mensaje}".lower()
        return any(t.lower() in base for t in textos)


def _cuerpo(r: requests.Response):
    if not r.content:
        return {}
    try:
        return r.json()
    except ValueError:
        return {"texto": r.text}


class Cliente:
    def __init__(self, sesion: Sesion, scope: str = FABRIC, base: str | None = None):
        self.sesion = sesion
        self.scope = scope
        self.base = (base or BASES[scope]).rstrip("/")
        self.http = requests.Session()

    def _cabeceras(self) -> dict:
        return {"Authorization": f"Bearer {self.sesion.token(self.scope)}"}

    def _url(self, ruta: str) -> str:
        return ruta if ruta.startswith("http") else f"{self.base}/{ruta.lstrip('/')}"

    def llamar(self, metodo: str, ruta: str, json=None, params=None, esperar_lro: bool = True):
        url = self._url(ruta)
        for intento in range(7):
            r = self.http.request(metodo, url, json=json, params=params, headers=self._cabeceras(), timeout=180)
            if r.status_code == 429 or (r.status_code in (500, 502, 503, 504) and intento < 6):
                time.sleep(min(int(r.headers.get("Retry-After", 10 * (intento + 1))), 90))
                continue
            break
        if r.status_code == 202 and esperar_lro and r.headers.get("Location"):
            return self._esperar(r)
        if r.status_code >= 400:
            raise ErrorApi(r.status_code, _cuerpo(r), metodo, url)
        return _cuerpo(r)

    def _esperar(self, r: requests.Response):
        """Sondea una operación larga de Fabric hasta que termina y devuelve su resultado."""
        ubicacion = r.headers["Location"]
        espera = int(r.headers.get("Retry-After", 5))
        while True:
            time.sleep(min(max(espera, 2), 30))
            s = self.http.get(ubicacion, headers=self._cabeceras(), timeout=120)
            if s.status_code == 429:
                espera = int(s.headers.get("Retry-After", 15))
                continue
            if s.status_code >= 400:
                raise ErrorApi(s.status_code, _cuerpo(s), "GET", ubicacion)
            cuerpo = _cuerpo(s)
            estado = cuerpo.get("status") if isinstance(cuerpo, dict) else None
            if estado in ("NotStarted", "Running", "Undefined") or (s.status_code == 202 and estado is None):
                espera = int(s.headers.get("Retry-After", espera))
                continue
            if estado in ("Failed", "Cancelled"):
                raise ErrorApi(400, cuerpo.get("error") or cuerpo, "LRO", ubicacion)
            if estado == "Succeeded":
                res = self.http.get(ubicacion.rstrip("/") + "/result", headers=self._cabeceras(), timeout=120)
                return _cuerpo(res) if res.status_code == 200 else cuerpo
            return cuerpo

    def listar(self, ruta: str, clave: str = "value", params=None) -> list:
        datos = self.llamar("GET", ruta, params=params)
        elementos = list(datos.get(clave, []))
        siguiente = datos.get("continuationUri") or datos.get("@odata.nextLink")
        while siguiente:
            datos = self.llamar("GET", siguiente)
            elementos += datos.get(clave, [])
            siguiente = datos.get("continuationUri") or datos.get("@odata.nextLink")
        return elementos


def reintentar(funcion, que: str, intentos: int = 6, espera: int = 20, si=lambda e: True):
    """Reintenta funcion() mientras falle con ErrorApi que cumpla 'si' (p. ej. replicación de Entra)."""
    from . import log

    for n in range(1, intentos + 1):
        try:
            return funcion()
        except ErrorApi as e:
            if n == intentos or not si(e):
                raise
            log.info(f"{que}: {e.codigo or e.status}. Reintento {n}/{intentos - 1} en {espera} s...")
            time.sleep(espera)
