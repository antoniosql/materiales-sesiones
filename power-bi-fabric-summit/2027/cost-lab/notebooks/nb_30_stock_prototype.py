# %% [markdown]
# # 30 · Prototipo de stock (cada 15 minutos) — el piloto que nadie apagó
# Patrón real de prototipo: calcula un "stock" muy simple y luego se queda **sondeando** si hay ficheros
# nuevos con `sleep`, manteniendo viva la sesión Spark sin hacer nada útil. En Item details se ve la
# diferencia entre la duración de la sesión y el trabajo real.

# %%
import time
from pyspark.sql import functions as F

ventas = spark.read.format("delta").load(f"{P['gold']}/Tables/fact_ventas")
stock = (ventas.where(F.col("fecha_dia") >= F.date_sub(F.current_date(), 30))
         .groupBy("store_id", "product_id").agg(F.sum("cantidad").alias("unidades_30d")))
stock.write.format("delta").mode("overwrite").save(f"{P['sandbox']}/Tables/stock_prototipo")

# %%
hold = int(CFG["stock_prototype_hold_seconds"])
waited = 0
while waited < hold:          # "esperando ficheros del ERP"…
    notebookutils.fs.exists(f"{P['sandbox']}/Files/erp_drop")
    time.sleep(30)
    waited += 30
print(f"sesión retenida {hold}s sin trabajo útil")
