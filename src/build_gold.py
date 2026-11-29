# Databricks notebook source
# MAGIC %md
# MAGIC # Build the gold table
# MAGIC The same notebook writes to `freshcart.dev` or `freshcart.prod`. The bundle target decides which (Ep 27).

# COMMAND ----------

dbutils.widgets.text("catalog", "freshcart")
dbutils.widgets.text("schema", "dev")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")
spark.sql(f"""
    CREATE OR REPLACE TABLE {catalog}.{schema}.daily_orders AS
    SELECT CAST(order_ts AS DATE) AS order_date, status, count(*) AS orders
    FROM freshcart.pipeline.orders_silver
    GROUP BY ALL
""")
display(spark.table(f"{catalog}.{schema}.daily_orders").orderBy("order_date", "status"))
