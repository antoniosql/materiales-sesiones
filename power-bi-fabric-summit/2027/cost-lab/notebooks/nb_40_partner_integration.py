# %% [markdown]
# # 40 · Integración del partner (pipeline horario, propiedad de consultor.externo@)
# Lo crea y lo programa el consultor (`02_seed_items.py --as-partner`). Cuando su cuenta se desactiva (D-10),
# el pipeline empieza a fallar: es la estación M5.

# %%
from pyspark.sql import functions as F

ventas = spark.read.format("delta").load(f"{P['gold']}/Tables/fact_ventas")
(ventas.where(F.col("fecha_dia") >= F.date_sub(F.current_date(), 7))
    .groupBy("fecha_dia", "store_id").agg(F.sum("importe").alias("importe"))
    .write.format("delta").mode("overwrite").save(f"{P['partner']}/Tables/export_marketplace"))
print("export_marketplace actualizado")
