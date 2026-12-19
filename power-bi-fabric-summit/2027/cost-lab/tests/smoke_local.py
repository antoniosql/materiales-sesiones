"""Prueba local de los notebooks con Spark + Delta OSS (sin Fabric), a escala mínima.

Requisitos solo para esta prueba: pip install pyspark==3.5.3 delta-spark==3.2.1 (y Java 11+).
Uso: python tests/smoke_local.py
Lo específico de Fabric (OPTIMIZE ... VORDER, propiedades V-Order) se neutraliza en la prueba.
Pensada para Linux o WSL: en Windows nativo, Spark local necesita winutils.
"""
import sys, os, json, pathlib, shutil, types, importlib.util
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession
LAB = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("seed", LAB / "02_seed_items.py")
sys.path.insert(0, str(LAB))
seed = importlib.util.module_from_spec(spec); spec.loader.exec_module(seed)

root = LAB / "tests" / "_lake"; shutil.rmtree(root, ignore_errors=True)
P = {k: str(root / k) for k in ["bronze","silver","gold","finanzas","sandbox","partner","onelakelab"]}
CFG = {"ventas_rows": 20000, "arrivals_rows_per_hour": 500, "unmaintained_files_per_append": 8,
       "unmaintained_files_per_day_partition": 2, "stock_prototype_hold_seconds": 0, "finance_close_minutes": 0.05,
       "finance_close_dates": [], "twin_mode": "unmaintained", "models": []}

b = (SparkSession.builder.master("local[2]").config("spark.sql.extensions","io.delta.sql.DeltaSparkSessionExtension")
     .config("spark.sql.catalog.spark_catalog","org.apache.spark.sql.delta.catalog.DeltaCatalog")
     .config("spark.sql.shuffle.partitions","8").config("spark.databricks.delta.allowArbitraryProperties.enabled","true").config("spark.ui.enabled","false"))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel("ERROR")

class FI:
    def __init__(s, p): s.path=str(p); s.name=p.name + ("/" if p.is_dir() else ""); s.isDir=p.is_dir(); s.size=p.stat().st_size
fs = types.SimpleNamespace(ls=lambda p: [FI(x) for x in pathlib.Path(p).iterdir()], exists=lambda p: os.path.exists(p))
notebookutils = types.SimpleNamespace(fs=fs)

def run(name, **over):
    src = (LAB/"notebooks"/name).read_text(encoding="utf-8").replace(" VORDER", "")
    nb = json.loads(seed.py_to_ipynb(src, "", None))
    code = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code")
    cfg = dict(CFG); cfg.update(over)
    g = {"spark": spark, "P": P, "CFG": cfg, "notebookutils": notebookutils, "display": lambda df: df.show(truncate=False)}
    print(f"\n===== {name} {over or ''}"); exec(compile(code, name, "exec"), g)

run("nb_00_generate_frasohome.py")
run("nb_05_arrivals.py")
run("nb_10_twin_unmaintained.py")          # primera vez: overwrite
run("nb_05_arrivals.py")
run("nb_10_twin_unmaintained.py")          # append (si no son las 02:00)
run("nb_11_twin_maintained.py")            # carga inicial
run("nb_05_arrivals.py")
run("nb_11_twin_maintained.py")            # merge
run("nb_01_medallion_daily.py")
run("nb_12_measure_twins.py")
run("nb_20_finance_full_reload.py", finance_close_dates=[__import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("Europe/Madrid")).date().isoformat()])
run("nb_30_stock_prototype.py")
run("nb_40_partner_integration.py")
run("nb_90_fix_twin.py")
run("nb_10_twin_unmaintained.py", twin_mode="fixed")
run("nb_12_measure_twins.py")
print("\nSMOKE OK")
