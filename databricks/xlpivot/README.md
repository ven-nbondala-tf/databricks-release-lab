# xlpivot in Databricks: Excel pivot tables from a notebook

A Databricks notebook that builds a native Excel pivot table report with xlpivot and saves it to a Unity Catalog volume.

## What it does

1. Builds a small sales DataFrame (replace it with your own table).
2. Writes the rows to a Data sheet with openpyxl.
3. Adds two pivot tables with `xlpivot.add`.
4. Saves the workbook to a volume.
5. Reads the Summary sheet back with pandas and Spark.
6. Runs `xlpivot.check` on the saved file.

## Prerequisites

- A Databricks notebook on compute with Python 3.10 or later. It was run on serverless compute.
- A Unity Catalog volume you can write to.

## Setup

Open `notebook.py` as a Databricks notebook and replace `<catalog>`, `<schema>` and `<volume>` in the second cell.

## Run

Run all cells. The file is saved as `/Volumes/<catalog>/<schema>/<volume>/sales_report.xlsx`.

## Expected result

`xlpivot.check` prints both pivots as current. The Summary sheet shows Region by Quarter with a grand total of 1770 at A3, and Revenue sum and count by Region at H3. Download the file and open it in Excel: the pivots work with the Fields pane.

## Cleanup

Delete `sales_report.xlsx` from the volume.
