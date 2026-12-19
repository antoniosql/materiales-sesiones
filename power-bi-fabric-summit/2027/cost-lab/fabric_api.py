"""Cliente mínimo para las APIs de Fabric, Power BI y Microsoft Graph.

- Autenticación: primero Azure CLI (az login), después navegador interactivo.
- Reintentos ante 429/503 con Retry-After.
- Operaciones largas (202 + x-ms-operation-id) resueltas hasta Succeeded/Failed.
- Paginación por continuationUri (Fabric) y @odata.nextLink / continuationUri (Power BI).
"""
from __future__ import annotations

import base64
import json
import pathlib
import sys
import time
from typing import Any, Iterator

import requests
from azure.identity import AzureCliCredential, ChainedTokenCredential, InteractiveBrowserCredential

FABRIC = "https://api.fabric.microsoft.com/v1"
PBI = "https://api.powerbi.com/v1.0/myorg"
GRAPH = "https://graph.microsoft.com/v1.0"
SCOPES = {
    "fabric": "https://api.fabric.microsoft.com/.default",
    "pbi": "https://analysis.windows.net/powerbi/api/.default",
    "graph": "https://graph.microsoft.com/.default",
}
HERE = pathlib.Path(__file__).resolve().parent
STATE_FILE = HERE / "state.json"


class ApiError(RuntimeError):
    pass


def load_config(path: str | None = None) -> dict:
    p = pathlib.Path(path) if path else HERE / "config.json"
    if not p.exists():
        sys.exit(f"No encuentro {p}. Copia config.example.json a config.json y rellénalo.")
    return json.loads(p.read_text(encoding="utf-8"))


def load_state() -> dict:
    return json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


class Client:
    def __init__(self, tenant_id: str | None = None, interactive: bool = False, login_hint: str | None = None):
        if interactive:
            # Útil para ejecutar como otro usuario (p. ej. el consultor externo)
            self.cred = InteractiveBrowserCredential(tenant_id=tenant_id, login_hint=login_hint)
        else:
            self.cred = ChainedTokenCredential(
                AzureCliCredential(tenant_id=tenant_id) if tenant_id else AzureCliCredential(),
                InteractiveBrowserCredential(tenant_id=tenant_id),
            )
        self._tokens: dict[str, Any] = {}
        self.session = requests.Session()

    # ------------------------------------------------------------------ auth
    def _token(self, api: str) -> str:
        tok = self._tokens.get(api)
        if not tok or tok.expires_on - 300 < time.time():
            tok = self.cred.get_token(SCOPES[api])
            self._tokens[api] = tok
        return tok.token

    def _base(self, api: str) -> str:
        return {"fabric": FABRIC, "pbi": PBI, "graph": GRAPH}[api]

    # --------------------------------------------------------------- request
    def request(self, method: str, path: str, api: str = "fabric", *, json_body: Any = None,
                params: dict | None = None, ok: tuple[int, ...] = (200, 201, 202, 204),
                wait_lro: bool = True, max_retries: int = 6) -> Any:
        url = path if path.startswith("http") else f"{self._base(api)}{path}"
        for attempt in range(max_retries):
            r = self.session.request(method, url, json=json_body, params=params,
                                     headers={"Authorization": f"Bearer {self._token(api)}"}, timeout=120)
            if r.status_code in (429, 503):
                wait = int(r.headers.get("Retry-After", 2 ** attempt * 5))
                print(f"   … {r.status_code}, reintento en {wait}s")
                time.sleep(wait)
                continue
            break
        if r.status_code not in ok:
            raise ApiError(f"{method} {url} -> {r.status_code}: {r.text[:800]}")
        if r.status_code == 202 and wait_lro and api == "fabric" and r.headers.get("x-ms-operation-id"):
            return self._wait_operation(r)
        if not r.content:
            return None
        try:
            return r.json()
        except ValueError:
            return r.text

    def _wait_operation(self, r: requests.Response) -> Any:
        op_id = r.headers["x-ms-operation-id"]
        delay = int(r.headers.get("Retry-After", 5))
        while True:
            time.sleep(delay)
            op = self.request("GET", f"/operations/{op_id}", wait_lro=False)
            status = op.get("status")
            if status == "Succeeded":
                try:
                    return self.request("GET", f"/operations/{op_id}/result", ok=(200,), wait_lro=False)
                except ApiError:
                    return op  # algunas operaciones no tienen /result
            if status == "Failed":
                raise ApiError(f"Operación {op_id} fallida: {json.dumps(op.get('error'), ensure_ascii=False)}")

    def get(self, path, api="fabric", **kw):
        return self.request("GET", path, api, **kw)

    def post(self, path, body=None, api="fabric", **kw):
        return self.request("POST", path, api, json_body=body, **kw)

    def patch(self, path, body=None, api="fabric", **kw):
        return self.request("PATCH", path, api, json_body=body, **kw)

    def delete(self, path, api="fabric", **kw):
        return self.request("DELETE", path, api, **kw)

    def paged(self, path: str, key: str = "value", api: str = "fabric", params: dict | None = None) -> Iterator[dict]:
        data = self.get(path, api, params=params)
        while True:
            yield from data.get(key, []) if isinstance(data, dict) else []
            nxt = (data or {}).get("continuationUri") or (data or {}).get("@odata.nextLink")
            if not nxt:
                return
            data = self.get(nxt, api)

    # ------------------------------------------------------------- helpers
    def user_id(self, upn: str) -> str:
        return self.get(f"/users/{upn}", api="graph", params={"$select": "id"})["id"]

    def capacity_id(self, display_name: str) -> str:
        for c in self.paged("/capacities"):
            if c["displayName"].lower() == display_name.lower():
                return c["id"]
        raise ApiError(f"No veo la capacidad '{display_name}'. ¿Eres admin de la capacidad y está activa?")

    def find_workspace(self, name: str) -> dict | None:
        return next((w for w in self.paged("/workspaces") if w["displayName"] == name), None)

    def items(self, ws_id: str, item_type: str | None = None) -> list[dict]:
        params = {"type": item_type} if item_type else None
        return list(self.paged(f"/workspaces/{ws_id}/items", params=params))

    def find_item(self, ws_id: str, name: str, item_type: str) -> dict | None:
        return next((i for i in self.items(ws_id, item_type) if i["displayName"] == name), None)

    def create_item(self, ws_id: str, item_type: str, name: str, description: str = "",
                    definition: dict | None = None, creation_payload: dict | None = None) -> dict:
        """Crea el item si no existe (por nombre y tipo). Devuelve el item."""
        existing = self.find_item(ws_id, name, item_type)
        if existing:
            return existing
        body: dict[str, Any] = {"displayName": name, "type": item_type, "description": description}
        if definition:
            body["definition"] = definition
        if creation_payload:
            body["creationPayload"] = creation_payload
        res = self.post(f"/workspaces/{ws_id}/items", body)
        return res if isinstance(res, dict) and res.get("id") else self.find_item(ws_id, name, item_type)

    def update_definition(self, ws_id: str, item_id: str, definition: dict) -> None:
        self.post(f"/workspaces/{ws_id}/items/{item_id}/updateDefinition", {"definition": definition})
