# %% [markdown]
# # 90 · Arreglo de la gemela sin mantenimiento (una vez, D-7, lo lanza `04_controls.py`)
# 1. Propiedades de mantenimiento (auto compaction, optimize write, V-Order).
# 2. `OPTIMIZE` con V-Order para compactar los ficheros pequeños.
# 3. `VACUUM` con la retención por defecto (7 días): libera versiones antiguas de más de una semana.
# A partir de aquí la gemela corre en modo `fixed` (MERGE incremental, ver nb_10).

# %%
from delta.tables import DeltaTable

p = f"{P['onelakelab']}/Tables/fact_ventas_sin_mantenimiento"
before = DeltaTable.forPath(spark, p).detail().first()["numFiles"]
spark.sql(f"""ALTER TABLE delta.`{p}` SET TBLPROPERTIES (
    'delta.autoOptimize.autoCompact' = 'true',
    'delta.autoOptimize.optimizeWrite' = 'true',
    'delta.parquet.vorder.enabled' = 'true')""")
spark.sql(f"OPTIMIZE delta.`{p}` VORDER")
DeltaTable.forPath(spark, p).vacuum(168)
after = DeltaTable.forPath(spark, p).detail().first()["numFiles"]
print(f"ficheros: {before:,} → {after:,}")
