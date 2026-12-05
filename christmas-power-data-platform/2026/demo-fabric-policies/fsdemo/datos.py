"""Datos sintéticos y deterministas de FraSoHome (misma semilla = mismas filas en cada ejecución)."""
import random
from datetime import date, timedelta

import pyarrow as pa

TIENDAS = ["MAD01", "BCN01", "VLC01", "ONLINE"]


def campanas_resultados(semilla: int = 2026) -> pa.Table:
    """Resultados de campañas por canal y tienda: es lo que Marketing comparte con la agencia."""
    rnd = random.Random(semilla)
    campanas = [
        ("FS-CMP-2026-01", "Rebajas de invierno"),
        ("FS-CMP-2026-02", "San Valentín: textil hogar"),
        ("FS-CMP-2026-03", "Primavera en la terraza"),
        ("FS-CMP-2026-04", "Día de la Madre"),
        ("FS-CMP-2026-05", "Verano exterior"),
        ("FS-CMP-2026-06", "Vuelta al cole: escritorios"),
        ("FS-CMP-2026-07", "Otoño cálido"),
        ("FS-CMP-2026-08", "Black Friday sofás"),
        ("FS-CMP-2026-09", "Navidad: mesa y decoración"),
        ("FS-CMP-2026-10", "Fidelización Oro: noche VIP"),
    ]
    filas = []
    for i, (cid, nombre) in enumerate(campanas):
        inicio = date(2026, 1, 8) + timedelta(days=34 * i)
        fin = inicio + timedelta(days=rnd.randint(10, 24))
        for canal in ("Email", "Instagram", "Google Ads", "Tienda"):
            for tienda in TIENDAS:
                if canal == "Tienda" and tienda == "ONLINE":
                    continue
                impresiones = rnd.randint(1_500, 9_000) if canal == "Tienda" else rnd.randint(8_000, 220_000)
                clics = int(impresiones * rnd.uniform(0.006, 0.035))
                conversiones = int(clics * rnd.uniform(0.01, 0.06))
                filas.append({
                    "campana_id": cid,
                    "campana": nombre,
                    "canal": canal,
                    "tienda": tienda,
                    "fecha_inicio": inicio,
                    "fecha_fin": fin,
                    "impresiones": impresiones,
                    "clics": clics,
                    "conversiones": conversiones,
                    "ingresos_eur": round(conversiones * rnd.uniform(85, 420), 2),
                    "coste_eur": round(impresiones * rnd.uniform(0.002, 0.009), 2),
                })
    return pa.Table.from_pylist(filas)


GENERADORES = {
    "campanas_resultados": campanas_resultados,
}
