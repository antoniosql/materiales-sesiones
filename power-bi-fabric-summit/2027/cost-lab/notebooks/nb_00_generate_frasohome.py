# %% [markdown]
# # 00 · Generador sintético FraSoHome (una sola vez, D-21)
# Crea bronze/silver/gold con los ids del caso FraSoHome (tiendas S001–S005 + ONLINE, productos P1000…, clientes C…).
# Escala con `CFG["ventas_rows"]`. Las celdas de parámetros `P` y `CFG` las inyecta `02_seed_items.py`.

# %%
from pyspark.sql import functions as F, Window
from delta.tables import DeltaTable

N = int(CFG["ventas_rows"])
def tpath(lh, table):
    return f"{P[lh]}/Tables/{table}"

spark.conf.set("spark.sql.parquet.vorder.default", "true")
spark.conf.set("spark.microsoft.delta.optimizeWrite.enabled", "true")

# %% [markdown]
# ## Dimensiones

# %%
tiendas = spark.createDataFrame([
    ("S001", "FraSoHome Madrid Centro", "FISICO", "Madrid", "Centro"),
    ("S002", "FraSoHome Barcelona Eixample", "FISICO", "Barcelona", "Cataluña"),
    ("S003", "FraSoHome Valencia Ruzafa", "FISICO", "Valencia", "Levante"),
    ("S004", "FraSoHome Sevilla Nervión", "FISICO", "Sevilla", "Andalucía"),
    ("S005", "FraSoHome Bilbao Abando", "FISICO", "Bilbao", "Norte"),
    ("ONLINE", "FraSoHome eCommerce", "ONLINE", "Madrid", "Central"),
], "store_id string, nombre_tienda string, canal string, ciudad string, region string")

categorias = [("Muebles", ["Sofás", "Mesas", "Estanterías", "Sillas"]),
              ("Decoración", ["Cuadros", "Espejos", "Jarrones"]),
              ("Iluminación", ["Lámparas", "Bombillas"]),
              ("Textil", ["Cojines", "Alfombras", "Cortinas"])]
cat_rows = [(c, s) for c, subs in categorias for s in subs]
cat_df = spark.createDataFrame(cat_rows, "categoria string, subcategoria string") \
    .withColumn("k", F.row_number().over(Window.orderBy("categoria", "subcategoria")) - 1)
n_cat = len(cat_rows)

productos = (spark.range(2000)
    .withColumn("product_id", F.concat(F.lit("P"), (F.col("id") + 1000).cast("string")))
    .withColumn("k", F.col("id") % n_cat)
    .join(cat_df, "k")
    .withColumn("precio_venta", F.round(F.lit(9.0) + F.rand(7) * 900, 2))
    .withColumn("coste_unitario", F.round(F.col("precio_venta") * (0.55 + F.rand(8) * 0.2), 2))
    .drop("id", "k"))

clientes = (spark.range(150000)
    .withColumn("customer_id", F.format_string("C%06d", F.col("id") + 1))
    .withColumn("nivel_fidelizacion", F.element_at(F.array(F.lit("Bronce"), F.lit("Plata"), F.lit("Oro")), (F.col("id") % 3 + 1).cast("int")))
    .withColumn("fecha_alta", F.date_add(F.lit("2018-01-01"), (F.rand(9) * 2500).cast("int")))
    .drop("id"))

for name, df in [("dim_tiendas", tiendas), ("dim_productos", productos), ("dim_clientes", clientes)]:
    for lh in ("bronze", "gold"):
        df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(tpath(lh, name))
print("dimensiones OK")

# %% [markdown]
# ## Hechos: ventas (bronze.ventas_src es la fuente de las gemelas de OneLake)

# %%
stores = ["S001", "S002", "S003", "S004", "S005", "ONLINE"]
ventas = (spark.range(1, N + 1).withColumnRenamed("id", "id_venta")
    # Dos años de historia que terminan AHORA: así el watermark de las cargas incrementales funciona
    .withColumn("fecha", F.expr("timestampadd(SECOND, -cast(rand(1) * 63072000 as int), current_timestamp())"))
    .withColumn("store_id", F.element_at(F.array(*[F.lit(s) for s in stores]), (F.col("id_venta") % 6 + 1).cast("int")))
    .withColumn("product_id", F.concat(F.lit("P"), ((F.rand(2) * 2000).cast("int") + 1000).cast("string")))
    .withColumn("customer_id", F.format_string("C%06d", (F.rand(3) * 150000).cast("int") + 1))
    .withColumn("cantidad", (F.rand(4) * 4).cast("int") + 1)
    .withColumn("precio_unitario", F.round(F.lit(9.0) + F.rand(5) * 900, 2))
    .withColumn("es_devolucion", (F.rand(6) < 0.06).cast("int"))
    .withColumn("importe", F.round(F.col("cantidad") * F.col("precio_unitario") * F.when(F.col("es_devolucion") == 1, -1).otherwise(1), 2))
    .withColumn("fecha_modificacion", F.col("fecha")))

ventas.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(tpath("bronze", "ventas_src"))
print(f"bronze.ventas_src: {N:,} filas")

# %% [markdown]
# ## Silver y gold (camino "bueno")

# %%
src = spark.read.format("delta").load(tpath("bronze", "ventas_src"))
silver = src.dropDuplicates(["id_venta"]).withColumn("fecha_dia", F.to_date("fecha"))
silver.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(tpath("silver", "ventas"))

gold = (spark.read.format("delta").load(tpath("silver", "ventas"))
    .select("id_venta", "fecha_dia", "store_id", "product_id", "customer_id", "cantidad", "importe", "es_devolucion", "fecha_modificacion"))
gold.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(tpath("gold", "fact_ventas"))

# Las gemelas parten del mismo estado inicial
for t in ("fact_ventas_sin_mantenimiento", "fact_ventas_mantenida"):
    if DeltaTable.isDeltaTable(spark, tpath("onelakelab", t)):
        print(f"{t} ya existe, no se toca")
print("silver/gold OK. Las gemelas se crean en su primera ejecución horaria.")
