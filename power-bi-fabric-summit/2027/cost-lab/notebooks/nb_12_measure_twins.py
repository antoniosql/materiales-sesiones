# %% [markdown]
# # 12 · Medición diaria de las gemelas (23:30)
# Guarda en `twin_metrics` lo que luego se enseña en el clip 3: ficheros de la versión actual, tamaño actual,
# tamaño real en OneLake (incluye versiones antiguas no limpiadas) y número de versiones.

# %%
import datetime
from pyspark.sql import functions as F
from delta.tables import DeltaTable

base = f"{P['onelakelab']}/Tables"
rows = []

def folder_bytes(path):
    total, stack = 0, [path]
    while stack:
        for f in notebookutils.fs.ls(stack.pop()):
            if f.isDir:
                if not f.name.startswith("_delta_log"):
                    stack.append(f.path)
            else:
                total += f.size
    return total

for t in ("fact_ventas_sin_mantenimiento", "fact_ventas_mantenida"):
    p = f"{base}/{t}"
    if not DeltaTable.isDeltaTable(spark, p):
        continue
    dt = DeltaTable.forPath(spark, p)
    d = dt.detail().first()
    rows.append((datetime.datetime.now(), t, int(d["numFiles"]), int(d["sizeInBytes"]),
                 folder_bytes(p), dt.history().count()))

df = spark.createDataFrame(rows, "measured_at timestamp, table_name string, num_files long, current_bytes long, onelake_bytes long, versions long")
df.write.format("delta").mode("append").save(f"{base}/twin_metrics")
display(df.withColumn("current_gb", F.round(F.col("current_bytes") / 1e9, 2))
          .withColumn("onelake_gb", F.round(F.col("onelake_bytes") / 1e9, 2)))
