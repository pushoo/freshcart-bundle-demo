# Databricks notebook source
# MAGIC %md
# MAGIC # Land one batch of orders
# MAGIC Writes one orders file into the FreshCart landing volume. The job passes `batch_id`.

# COMMAND ----------

dbutils.widgets.text("batch_id", "4")
batch_id = int(dbutils.widgets.get("batch_id"))

# COMMAND ----------

from freshcart_gen import generate_batch

paths = generate_batch("/Volumes/freshcart/raw/landing", batch_id=batch_id)
print(f"batch {batch_id}:", paths[-1])
