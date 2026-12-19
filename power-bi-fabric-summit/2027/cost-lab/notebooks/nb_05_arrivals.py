# %% [markdown]
# # 05 · Llegada de ventas nuevas (cada hora, en :00)
# Añade un lote de ventas nuevas a `bronze.ventas_src`. Es la fuente común de las dos gemelas de OneLake,
# así que las dos ven exactamente los mismos datos.

# %%
from pyspark.sql import functions as F
from delta.tables import DeltaTable

src_path = f"{P['bronze']}/Tables/ventas_src"
n = int(CFG["arrivals_rows_per_hour"])
max_id = spark.read.format("delta").load(src_path).agg(F.max("id_venta")).first()[0] or 0
stores = ["S001", "S002", "S003", "S004", "S005", "ONLINE"]

batch = (spark.range(max_id + 1, max_id + n + 1).withColumnRenamed("id", "id_venta")
    .withColumn("fecha", F.current_timestamp())
    .withColumn("store_id", F.element_at(F.array(*[F.lit(s) for s in stores]), (F.col("id_venta") % 6 + 1).cast("int")))
    .withColumn("product_id", F.concat(F.lit("P"), ((F.rand() * 2000).cast("int") + 1000).cast("string")))
    .withColumn("customer_id", F.format_string("C%06d", (F.rand() * 150000).cast("int") + 1))
    .withColumn("cantidad", (F.rand() * 4).cast("int") + 1)
    .withColumn("precio_unitario", F.round(F.lit(9.0) + F.rand() * 900, 2))
    .withColumn("es_devolucion", (F.rand() < 0.06).cast("int"))
    .withColumn("importe", F.round(F.col("cantidad") * F.col("precio_unitario") * F.when(F.col("es_devolucion") == 1, -1).otherwise(1), 2))
    .withColumn("fecha_modificacion", F.current_timestamp()))

# Bronze se mantiene bien: optimize write + compactación diaria a las 04:00
spark.conf.set("spark.microsoft.delta.optimizeWrite.enabled", "true")
batch.coalesce(1).write.format("delta").mode("append").save(src_path)

import datetime
from zoneinfo import ZoneInfo  # Spark corre en UTC; los horarios del lab son de Madrid
if datetime.datetime.now(ZoneInfo("Europe/Madrid")).hour == 4:
    DeltaTable.forPath(spark, src_path).optimize().executeCompaction()
print(f"+{n:,} filas (ids {max_id + 1}–{max_id + n})")
