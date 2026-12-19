# %% [markdown]
# # 50 · Refresco de los modelos "copia" (fallback)
# Solo se crea si el servicio no acepta la programación de refresco de los modelos sintéticos.
# Lanza el refresco de cada modelo de `CFG["models"]` con semantic-link.

# %%
import sempy.fabric as fabric

for m in CFG["models"]:
    try:
        fabric.refresh_dataset(dataset=m["id"], workspace=m["ws"])
        print("refresco lanzado:", m["id"])
    except Exception as e:  # que un modelo no bloquee al resto
        print("error en", m["id"], e)
