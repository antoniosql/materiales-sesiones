# %% [markdown]
# # 11 · Gemela MANTENIDA (cada hora, en :20)
# - MERGE incremental por `fecha_modificacion` (watermark), sin particionar por día.
# - Optimize write + **auto compaction** como propiedades de tabla; V-Order activado (la consume Direct Lake).
# - `VACUUM` semanal (domingo 03:00) con la retención por defecto de 7 días.

# %%
import datetime
from zoneinfo import ZoneInfo  # Spark corre en UTC; los horarios del lab son de Madrid
from pyspark.sql import functions as F
from delta.tables import DeltaTable

src_path = f"{P['bronze']}/Tables/ventas_src"
dst_path = f"{P['onelakelab']}/Tables/fact_ventas_mantenida"
now = datetime.datetime.now(ZoneInfo("Europe/Madrid"))
spark.conf.set("spark.sql.parquet.vorder.default", "true")
spark.conf.set("spark.microsoft.delta.optimizeWrite.enabled", "true")

src = spark.read.format("delta").load(src_path).withColumn("fecha_dia", F.to_date("fecha"))

# %%
if not DeltaTable.isDeltaTable(spark, dst_path):
    src.write.format("delta").mode("overwrite").save(dst_path)
    spark.sql(f"""ALTER TABLE delta.`{dst_path}` SET TBLPROPERTIES (
        'delta.autoOptimize.autoCompact' = 'true',
        'delta.autoOptimize.optimizeWrite' = 'true',
        'delta.parquet.vorder.enabled' = 'true')""")
    print("carga inicial + propiedades de mantenimiento")
else:
    dt = DeltaTable.forPath(spark, dst_path)
    last = dt.toDF().agg(F.max("fecha_modificacion")).first()[0]
    changes = src.where(F.col("fecha_modificacion") > F.lit(last))
    (dt.alias("t").merge(changes.alias("s"), "t.id_venta = s.id_venta")
       .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
    print(f"MERGE incremental: {changes.count():,} filas")

# %%
if now.weekday() == 6 and now.hour == 3:
    DeltaTable.forPath(spark, dst_path).vacuum(168)
    print("VACUUM semanal")
