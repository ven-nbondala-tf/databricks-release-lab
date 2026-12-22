# Databricks notebook source
# MAGIC %md
# MAGIC # Build an Excel pivot table from a Databricks notebook with xlpivot
# MAGIC Replace the placeholders in the next cell, then run the notebook on serverless compute.

# COMMAND ----------

# MAGIC %pip install xlpivot

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

CATALOG = "<catalog>"
SCHEMA = "<schema>"
VOLUME = "<volume>"
OUT = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}/sales_report.xlsx"

# COMMAND ----------

# Step 1: a small sales table. Use your own table here.
from pyspark.sql import functions as F

sales = spark.createDataFrame(
    [
        ("East", "Q1", "Online", 100), ("East", "Q1", "Store", 150),
        ("East", "Q2", "Online", 200), ("East", "Q2", "Store", 120),
        ("West", "Q1", "Online", 300), ("West", "Q1", "Store", 80),
        ("West", "Q2", "Online", 250), ("West", "Q2", "Store", 170),
        ("North", "Q1", "Online", 90), ("North", "Q1", "Store", 60),
        ("North", "Q2", "Online", 140), ("North", "Q2", "Store", 110),
    ],
    ["Region", "Quarter", "Channel", "Revenue"],
)
display(sales)

# COMMAND ----------

# Step 2: put the rows on a Data sheet with openpyxl.
import openpyxl

wb = openpyxl.Workbook()
data = wb.active
data.title = "Data"
data.append(sales.columns)
for row in sales.collect():
    data.append(list(row))
summary = wb.create_sheet("Summary", 0)

# COMMAND ----------

# Step 3: add the pivot tables. Each one is a real Excel pivot table.
import xlpivot

xlpivot.add(
    data,
    target=summary["A3"],
    rows=["Region"],
    columns=["Quarter"],
    values={"Revenue": "sum"},
    name="RevenueByRegion",
)
xlpivot.add(
    data,
    target=summary["H3"],
    rows=["Region"],
    values=[("Revenue", "sum"), ("Revenue", "count")],
    name="RevenueAndCount",
)
# the second pivot has two aggregations of one field, so it uses the list form

# COMMAND ----------

# Step 4: save to local disk, then copy to a Unity Catalog volume.
# A volume path cannot be written with random access, and an .xlsx file is a zip archive.
import shutil

LOCAL = "/tmp/sales_report.xlsx"
wb.save(LOCAL)
shutil.copyfile(LOCAL, OUT)
print("saved", OUT)

# COMMAND ----------

# Step 5: read the file back. The pivot cells hold real numbers, so pandas and Spark see them.
import pandas as pd

back = pd.read_excel(OUT, sheet_name="Summary", header=None, skiprows=2, usecols="A:D", nrows=5)
display(spark.createDataFrame(back.astype(str)))

# COMMAND ----------

# Step 6: check the stored numbers against the source.
report = xlpivot.check(OUT)
print(report)
assert report.ok
