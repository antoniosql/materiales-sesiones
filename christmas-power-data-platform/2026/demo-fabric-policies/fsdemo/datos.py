"""Datos sintéticos y deterministas de FraSoHome (misma semilla = mismas filas en cada ejecución)."""
import random
import unicodedata
from datetime import date, timedelta

import pyarrow as pa

TIENDAS = ["MAD01", "BCN01", "VLC01", "ONLINE"]


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").lower()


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


def clientes_fidelizacion(n: int = 500, semilla: int = 2026) -> pa.Table:
    """Clientes del programa de fidelización con datos personales ficticios: nunca sale del tenant."""
    rnd = random.Random(semilla)
    nombres = ["Lucía", "Martín", "Sofía", "Hugo", "Valeria", "Mateo", "Carmen", "Pablo", "Elena", "Daniel",
               "Noa", "Álvaro", "Irene", "Diego", "Paula", "Adrián", "Marta", "Javier", "Laura", "Sergio"]
    apellidos = ["García", "Fernández", "López", "Martínez", "Sánchez", "Pérez", "Gómez", "Díaz",
                 "Romero", "Álvarez", "Torres", "Vázquez", "Castro", "Rey", "Otero", "Varela"]
    filas = []
    for i in range(1, n + 1):
        nombre, ap1, ap2 = rnd.choice(nombres), rnd.choice(apellidos), rnd.choice(apellidos)
        tier = rnd.choices(["Bronce", "Plata", "Oro"], weights=[60, 30, 10])[0]
        filas.append({
            "cliente_id": f"FS-C{i:06d}",
            "nombre": nombre,
            "apellidos": f"{ap1} {ap2}",
            "email": f"{_sin_tildes(nombre)}.{_sin_tildes(ap1)}{i}@example.com",
            "telefono": f"+34 6{rnd.randint(10, 99)} {rnd.randint(100, 999)} {rnd.randint(100, 999)}",
            "tier": tier,
            "puntos": rnd.randint(0, 2_000) * {"Bronce": 1, "Plata": 3, "Oro": 8}[tier],
            "tienda_habitual": rnd.choice(TIENDAS),
            "fecha_alta": date(2019, 1, 1) + timedelta(days=rnd.randint(0, 2_700)),
            "gasto_12m_eur": round(rnd.uniform(40, 900) * {"Bronce": 1, "Plata": 2.5, "Oro": 6}[tier], 2),
            "consentimiento_marketing": rnd.random() < 0.72,
        })
    return pa.Table.from_pylist(filas)


GENERADORES = {
    "campanas_resultados": campanas_resultados,
    "clientes_fidelizacion": clientes_fidelizacion,
}
