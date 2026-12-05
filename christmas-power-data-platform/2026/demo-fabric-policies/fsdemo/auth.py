"""Tokens con MSAL (device code) y caché persistente por perfil en .cache/msal_<perfil>.json.

Un perfil es una identidad: 'admin' (quien despliega) o 'persona_<clave>' (Nuria, David...).
Tras el primer login, los tokens de Fabric, Graph, ARM y OneLake se renuevan en silencio.
"""
import msal

from .config import CACHE

FABRIC = "https://api.fabric.microsoft.com/.default"
GRAPH = "https://graph.microsoft.com/.default"
ARM = "https://management.azure.com/.default"
STORAGE = "https://storage.azure.com/.default"


class Sesion:
    def __init__(self, cfg: dict, perfil: str, login_hint: str | None = None):
        self.perfil = perfil
        self.login_hint = login_hint
        self.ruta = CACHE / f"msal_{perfil}.json"
        self.cache = msal.SerializableTokenCache()
        if self.ruta.exists():
            self.cache.deserialize(self.ruta.read_text(encoding="utf-8"))
        self._tenant = cfg["tenant"].get("id") or cfg["tenant"]["dominio"]
        self._client_id = cfg["auth"]["client_id"]
        self._app = None

    @property
    def app(self) -> msal.PublicClientApplication:
        if self._app is None:  # se crea al pedir el primer token (MSAL consulta el tenant al construirse)
            try:
                self._app = msal.PublicClientApplication(
                    self._client_id,
                    authority=f"https://login.microsoftonline.com/{self._tenant}",
                    token_cache=self.cache,
                )
            except ValueError as e:
                raise SystemExit(f"Entra no reconoce el tenant '{self._tenant}'. Revisa FS_TENANT_DOMINIO "
                                 "(o pon FS_TENANT_ID) en .env.") from e
        return self._app

    def _persistir(self) -> None:
        if self.cache.has_state_changed:
            CACHE.mkdir(parents=True, exist_ok=True)
            self.ruta.write_text(self.cache.serialize(), encoding="utf-8")

    def _cuenta(self):
        cuentas = self.app.get_accounts(username=self.login_hint) if self.login_hint else self.app.get_accounts()
        return cuentas[0] if cuentas else None

    def usuario(self) -> str | None:
        cuenta = self._cuenta()
        return cuenta["username"] if cuenta else None

    def token(self, scope: str = FABRIC, interactivo: bool = True) -> str:
        cuenta = self._cuenta()
        resultado = self.app.acquire_token_silent([scope], account=cuenta) if cuenta else None
        if not resultado:
            if not interactivo:
                raise RuntimeError(f"No hay sesión guardada para '{self.perfil}'. Haz el login primero.")
            flujo = self.app.initiate_device_flow(scopes=[scope])
            if "user_code" not in flujo:
                raise RuntimeError(f"No se pudo iniciar el login: {flujo}")
            quien = f" como {self.login_hint}" if self.login_hint else ""
            print(f"\n  Inicia sesión{quien}. Si es otra persona, usa una ventana privada.\n  {flujo['message']}\n")
            resultado = self.app.acquire_token_by_device_flow(flujo)
        self._persistir()
        if "access_token" not in resultado:
            detalle = resultado.get("error_description", resultado)
            raise RuntimeError(f"Error de autenticación ({self.perfil}): {detalle}")
        return resultado["access_token"]
