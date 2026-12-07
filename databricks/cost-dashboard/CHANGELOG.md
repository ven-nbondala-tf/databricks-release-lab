# Changelog

## 1.0.0 (2026-12-06)

First release.

### Added

- A daily refresh job and summary tables, so the dashboard reads small tables instead of the billing system tables:
  - `fact_spend_daily`: daily usage at list price, by workspace, product, SKU, object and identity.
  - `fact_job_runs_daily`: run counts and failed and repaired run spend for the Jobs page.
  - `fact_spend_tag`: daily spend by tag key and value.
  - Name tables for workspaces, jobs, pipelines, clusters, warehouses, notebooks and identities.
  - `meta_refresh` and `dq_results`: what each run wrote, and data quality checks that stop the job when a table does not match the system tables.
- A bundle (`databricks.yml`) that deploys the dashboard and the refresh job, with a daily schedule at 04:30 UTC.
- Pages:
  - About: a short guide for viewers.
  - Jobs: job spend, runs, spend on failed and repaired runs, and job details.
  - Pipelines: pipeline spend and details.
  - SQL Warehouses: warehouse spend, plus spend on materialized views and streaming tables.
  - All-Purpose Compute: cluster spend and details.
  - Notebooks: notebook spend and details.
  - Genie: billed spend and free DBUs by surface, channel and user.
  - Other Products: every product that has no page of its own.
  - Spend by User: spend per user and service principal, with the product mix.
  - Spend by Tag: spend per tag key and value, and untagged spend.
- On every page: Date Range and Workspace filters, a Periods by switch (day, week or month) and charts that filter each other when you click them.
- On every product page: a period-over-period table and a details table ready to export.
- A Discount % global filter that applies to every page.

### Changed

- The Usage Overview page is now Spend Overview. It gained DBU counters, a month-end projection, a Group by switch for the breakdown, and a Cost Drivers table.
- Change counters show the amount of the change, red when up and green when down, with the previous amount and percentage in the title.
- The dashboard is named Databricks Spend Dashboard. The Global Filters page is kept.

### Removed

- The Top N, Tag Matching, Top Objects and README pages, and the datasets and filters only they used. Spend by Tag replaces Tag Matching.

### Known gaps

- There are no pages for model serving, vector search, apps or Lakebase. Their usage appears on Other Products.
- SQL warehouse spend has no user, because the billing table does not name one.
- Repaired runs are inferred from the job run timeline, which Databricks does not document.
- The All-Purpose Compute page was tested on synthetic cluster data only.
