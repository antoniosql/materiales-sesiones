# %% [markdown]
# # 01 · Medallion diario "bueno" (03:00)
# Incremental de verdad: bronze → silver → gold con MERGE por `fecha_modificacion`. Es la referencia con la que
# se compara todo lo demás.

# %%
from pyspark.sql import functions as F
from delta.tables import DeltaTable

def tpath(lh, t):
    return f"{P[lh]}/Tables/{t}"

spark.conf.set("spark.microsoft.delta.optimizeWrite.enabled", "true")

silver_t = DeltaTable.forPath(spark, tpath("silver", "ventas"))
wm = silver_t.toDF().agg(F.max("fecha_modificacion")).first()[0]
changes = (spark.read.format("delta").load(tpath("bronze", "ventas_src"))
           .where(F.col("fecha_modificacion") > F.lit(wm))
           .dropDuplicates(["id_venta"])
           .withColumn("fecha_dia", F.to_date("fecha")))
n = changes.count()

(silver_t.alias("t").merge(changes.alias("s"), "t.id_venta = s.id_venta")
    .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())

gold_cols = ["id_venta", "fecha_dia", "store_id", "product_id", "customer_id", "cantidad", "importe", "es_devolucion", "fecha_modificacion"]
(DeltaTable.forPath(spark, tpath("gold", "fact_ventas")).alias("t")
    .merge(changes.select(*gold_cols).alias("s"), "t.id_venta = s.id_venta")
    .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())

import datetime
from zoneinfo import ZoneInfo  # Spark corre en UTC; los horarios del lab son de Madrid
if datetime.datetime.now(ZoneInfo("Europe/Madrid")).date().weekday() == 6:  # domingo: mantenimiento semanal
    for lh, t in (("silver", "ventas"), ("gold", "fact_ventas")):
        dt = DeltaTable.forPath(spark, tpath(lh, t))
        dt.optimize().executeCompaction()
        dt.vacuum(168)
print(f"{n:,} cambios propagados a silver y gold")
