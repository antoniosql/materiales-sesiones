# %% [markdown]
# # 20 · Recarga completa de Finanzas (01:00, 08:00 y 12:00)
# El antipatrón de la estación M3: recalcula todo desde gold cada vez, sin incremental. En los días de cierre
# (`CFG["finance_close_dates"]`) además "cuadra" durante `finance_close_minutes` minutos con agregaciones pesadas.
# En una F4 esto agota el suavizado de 24 h y provoca throttling en el informe de Finanzas.

# %%
import datetime, time
from zoneinfo import ZoneInfo  # Spark corre en UTC; los horarios del lab son de Madrid
from pyspark.sql import functions as F

gold = f"{P['gold']}/Tables"
fin = f"{P['finanzas']}/Tables"
today = datetime.datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat()
is_close = today in CFG.get("finance_close_dates", [])

spark.conf.set("spark.microsoft.delta.optimizeWrite.enabled", "false")
ventas = spark.read.format("delta").load(f"{gold}/fact_ventas")
prod = spark.read.format("delta").load(f"{gold}/dim_productos")

# %%
cierre = (ventas.join(prod, "product_id")
    .withColumn("margen", F.col("importe") - F.col("cantidad") * F.col("coste_unitario"))
    .groupBy(F.date_trunc("month", "fecha_dia").alias("mes"), "store_id", "categoria", "subcategoria")
    .agg(F.sum("importe").alias("ventas_brutas"),
         F.sum(F.when(F.col("es_devolucion") == 1, F.col("importe"))).alias("devoluciones"),
         F.sum("margen").alias("margen"), F.countDistinct("customer_id").alias("clientes")))
cierre.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{fin}/cierre_mensual")
print("cierre_mensual recalculado entero")

# %%
if is_close:
    minutes = int(CFG["finance_close_minutes"])
    deadline = time.time() + minutes * 60
    spine = spark.range(0, 60).withColumnRenamed("id", "escenario")
    i = 0
    while time.time() < deadline:
        # "Escenarios de conciliación": cross join + ventanas. Caro a propósito.
        (ventas.sample(0.2, seed=i).crossJoin(spine)
            .withColumn("ajuste", F.col("importe") * (1 + F.col("escenario") / 1000))
            .groupBy("escenario", "store_id").agg(F.sum("ajuste").alias("total"), F.stddev("ajuste").alias("sd"))
            .write.format("delta").mode("overwrite").save(f"{fin}/cierre_escenarios"))
        i += 1
    print(f"día de cierre: {i} iteraciones en {minutes} min")
