# %% [markdown]
# # 10 · Gemela SIN mantenimiento (cada hora, en :15)
# Cómo empieza casi todo el mundo:
# - **Cada hora**: `append` de lo que ha llegado, repartido en muchos ficheros pequeños, sin optimize write.
# - **A las 02:00**: `overwrite` completo de la tabla "por si acaso", particionada por día (antipatrón en una tabla
#   de este tamaño) → reescribe todo, deja las versiones antiguas y multiplica los ficheros.
# - Sin `OPTIMIZE`, sin `VACUUM`, V-Order desactivado (el valor por defecto en workspaces nuevos).
#
# Si `CFG["twin_mode"] == "fixed"` (lo pone `04_controls.py` en D-7), se comporta como la gemela mantenida.

# %%
import datetime
from zoneinfo import ZoneInfo  # Spark corre en UTC; los horarios del lab son de Madrid
from pyspark.sql import functions as F
from delta.tables import DeltaTable

src_path = f"{P['bronze']}/Tables/ventas_src"
dst_path = f"{P['onelakelab']}/Tables/fact_ventas_sin_mantenimiento"
mode = CFG.get("twin_mode", "unmaintained")
now = datetime.datetime.now(ZoneInfo("Europe/Madrid"))

# %%
if mode == "unmaintained":
    spark.conf.set("spark.sql.parquet.vorder.default", "false")
    spark.conf.set("spark.microsoft.delta.optimizeWrite.enabled", "false")
    spark.conf.set("spark.databricks.delta.autoCompact.enabled", "false")
    src = spark.read.format("delta").load(src_path).withColumn("fecha_dia", F.to_date("fecha"))
    exists = DeltaTable.isDeltaTable(spark, dst_path)

    if not exists or now.hour == 2:
        files_per_day = int(CFG["unmaintained_files_per_day_partition"])
        (src.repartition(files_per_day * 731, "fecha_dia", (F.col("id_venta") % files_per_day))
            .write.format("delta").mode("overwrite").option("overwriteSchema", "true")
            .partitionBy("fecha_dia").save(dst_path))
        print("overwrite completo (02:00)")
    else:
        last = spark.read.format("delta").load(dst_path).agg(F.max("fecha_modificacion")).first()[0]
        new = src.where(F.col("fecha_modificacion") > F.lit(last))
        new.repartition(int(CFG["unmaintained_files_per_append"])).write.format("delta") \
            .mode("append").partitionBy("fecha_dia").save(dst_path)
        print(f"append horario: {new.count():,} filas")

# %%
if mode == "fixed":
    # Mismo comportamiento que la gemela mantenida: MERGE incremental + auto compaction + VACUUM semanal
    spark.conf.set("spark.microsoft.delta.optimizeWrite.enabled", "true")
    dt = DeltaTable.forPath(spark, dst_path)
    last = dt.toDF().agg(F.max("fecha_modificacion")).first()[0]
    changes = (spark.read.format("delta").load(src_path)
               .where(F.col("fecha_modificacion") > F.lit(last))
               .withColumn("fecha_dia", F.to_date("fecha")))
    (dt.alias("t").merge(changes.alias("s"), "t.id_venta = s.id_venta")
       .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
    if now.weekday() == 6 and now.hour == 3:
        dt.vacuum(168)
    print("modo fixed: MERGE incremental")
