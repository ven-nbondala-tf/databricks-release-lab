# Databricks Spend Dashboard

Guide on Medium: [Spend Dashboard in Databricks: Build It from System Tables](https://medium.com/@nagarajubru/spend-dashboard-in-databricks-build-it-from-system-tables-e733abc09323)

An AI/BI dashboard that shows what your Databricks usage costs, which products, workspaces, objects, users and tags drive it, and how it compares with the previous period.

A job rebuilds a small set of summary tables once a day from the billing system tables. The dashboard reads only those tables, so pages stay fast and viewers do not need access to the system tables.

## What it answers

| Who | Questions | Pages |
|---|---|---|
| Finance and FinOps | What did we spend this month and how does it compare? Which workspaces and products grew? How much spend is untagged? | Spend Overview, Spend by Tag |
| Platform admins | Which workspaces, SKUs and objects drive spend? How much runs on serverless and how much on classic compute? Who spends the most? | Spend Overview, Spend by User, the details table on each product page |
| Data engineering | Which jobs and pipelines cost most? What do failed and repaired runs cost? | Jobs, Pipelines |
| Analytics and BI | Which SQL warehouses cost most, who owns them, and what do materialized views and streaming tables cost? | SQL Warehouses |
| Data science and notebook users | Which clusters and notebooks cost most? | All-Purpose Compute, Notebooks |
| Genie owners | What does Genie cost by surface and by user, and how much usage is free? | Genie |
| Team leads | What did my team spend? | The Workspace filter on any page, Spend by User, Spend by Tag |

## Pages

| Page | What it shows |
|---|---|
| About | A short guide for viewers: how to use a page, where to look, how spend is calculated. |
| Spend Overview | Spend in the range and month to date, a month-end projection, DBUs, spend over time, a breakdown by product, workspace or compute type, a period-over-period table by product, and the objects that drive the change (Cost Drivers). |
| Jobs | Job spend, runs, spend on failed and repaired runs, average spend per run, top jobs, and a job details table. |
| Pipelines | Pipeline spend by SKU, workspace and compute type, top pipelines, and pipeline details with first and last usage. |
| SQL Warehouses | Warehouse spend, top warehouses, spend on materialized views and streaming tables, and warehouse details with owner, type and size. |
| All-Purpose Compute | Cluster spend, top clusters, and cluster details with owner, source, runtime and auto stop. |
| Notebooks | Notebook spend, top notebooks and users, and notebook details. |
| Genie | Billed spend and free DBUs by surface, channel and user, with the billing rules from the Databricks documentation. |
| Other Products | Every product that has no page of its own, for example storage, networking and predictive optimization. |
| Spend by User | Spend per user and service principal, with the product mix of each. |
| Spend by Tag | Spend per tag key and value, untagged spend and its share of the total. |

Every page has a Date Range, a Workspace filter and charts that filter each other when you click them. Period-over-period tables follow the filters but not chart clicks.

![Spend Overview page with spend counters, a trend chart, a breakdown by product and a Cost Drivers table](images/spend-overview.png)

*Spend Overview: counters, trend, breakdown by product and the objects that drive the change.*

![Jobs page with job counters, failed run spend, top jobs and a job details table](images/jobs.png)

*Jobs: spend, runs, failed run spend, top jobs and job details.*

![SQL Warehouses page with warehouse spend, materialized views and streaming tables, and warehouse details](images/sql-warehouses.png)

*SQL Warehouses: warehouse spend and the spend on materialized views and streaming tables.*

![Spend by Tag page with untagged spend, spend by tag key and a tag details table](images/spend-by-tag.png)

*Spend by Tag: tagged and untagged spend by key and value.*

## How it works

The refresh job `spend-dashboard-refresh` runs these steps in order:

1. `00_setup.sql` creates the schema and the summary tables if they do not exist.
2. `10_dimensions.sql` rebuilds the name tables for workspaces, jobs, pipelines, clusters, warehouses, notebooks and identities.
3. `20_fact_spend.sql` writes `fact_spend_daily`: daily usage priced at list price, one row per day, workspace, product, SKU, object and identity.
4. `25_fact_job_runs.sql` writes `fact_job_runs_daily`, used for run counts and failed and repaired run spend on the Jobs page.
5. `22_fact_spend_tag.sql` writes `fact_spend_tag`: one row per day, workspace, product, tag key and tag value.
6. `30_checks.sql` writes data quality checks to `dq_results`, including a reconcile of every fact to the system tables.
7. `35_meta.sql` records what the run wrote in `meta_refresh`.
8. `40_assert.sql` fails the job if any check failed.

The job takes one parameter, `mode`. `incremental` rebuilds the last 7 days and is the daily default. `backfill` rebuilds the last 13 months and is what you run first.

## Prerequisites

- A Unity Catalog workspace with system tables enabled for billing, access, compute and lakeflow.
- A serverless SQL warehouse to run the job and the dashboard.
- Databricks CLI with bundle support. The bundle was written with CLI version 1.24.
- `SELECT` on these system tables for the identity that deploys and runs the job:
  `system.billing.usage`, `system.billing.list_prices`, `system.access.workspaces_latest`, `system.compute.clusters`, `system.compute.warehouses`, `system.lakeflow.jobs`, `system.lakeflow.job_run_timeline`, `system.lakeflow.pipelines`.
- `USE CATALOG` and `CREATE SCHEMA` on the catalog where the summary tables go, or a schema you create yourself.

## Setup

1. Authenticate the CLI to your workspace:

   ```bash
   databricks auth login --host https://<workspace-url>
   ```

2. From this folder, check the bundle:

   ```bash
   databricks bundle validate -t prod \
     --var="warehouse_id=<warehouse-id>" --var="catalog=<catalog>" --var="schema=<schema>"
   ```

3. Deploy the dashboard and the job:

   ```bash
   databricks bundle deploy -t prod \
     --var="warehouse_id=<warehouse-id>" --var="catalog=<catalog>" --var="schema=<schema>"
   ```

4. Run the first load. This builds 13 months of history:

   ```bash
   databricks bundle run spend_dashboard_refresh -t prod --params mode=backfill \
     --var="warehouse_id=<warehouse-id>" --var="catalog=<catalog>" --var="schema=<schema>"
   ```

5. Open the dashboard from the Dashboards page of your workspace. It opens on the About page.

The job is scheduled daily at 04:30 UTC. To deploy it without the schedule running, add `--var="schedule_status=PAUSED"` to the deploy command.

### Variables

| Variable | Default | Meaning |
|---|---|---|
| `catalog` | `main` | Catalog that holds the summary schema. |
| `schema` | `spend_dashboard` | Schema that holds the summary tables. |
| `warehouse_id` | none | SQL warehouse for the job and the dashboard. |
| `embed_credentials` | `false` | With `false`, viewers need access to the summary tables. With `true`, the dashboard is published with the deployer's credentials and viewers need no table access. |
| `schedule_status` | `UNPAUSED` | Set to `PAUSED` to deploy the daily schedule without running it. |

## Expected result

After the backfill finishes:

- The schema contains `fact_spend_daily`, `fact_job_runs_daily`, `fact_spend_tag`, the `dim_` tables, `meta_refresh` and `dq_results`.
- Every check in `dq_results` for the latest run is PASS or INFO.
- The freshness line on each page reads "Data through" yesterday's date.
- The total on Spend Overview matches the sum of the product pages, and Other Products catches every product that has no page of its own.

## How spend is calculated

Spend is usage multiplied by the list price in USD of the SKU that applied when the usage happened. It is not your invoice: it excludes negotiated discounts unless you enter one in the Discount % global filter, and it excludes cloud provider charges.

- Classic compute shows Databricks DBU spend only. Your cloud provider bills virtual machines, disks and networking separately.
- Genie free usage has no list price, so it appears as Free DBUs and never as $0.
- Usage records are summed as they are, including corrections.
- The dashboard queries return no records from workspaces outside the current workspace's cloud region.

## Things to know

- SQL warehouse usage has no user in the billing table, so Spend by User lists it as No user.
- A usage record with several tags counts under each tag. Tag spend adds up within one tag key only, and Spend by Tag takes its total from `fact_spend_daily`.
- Repaired runs are inferred from `job_run_timeline` rows with more than one result state. That behavior is not documented by Databricks. Runs submitted with `SUBMIT_RUN` and workflow runs are not counted as job runs.
- The All-Purpose Compute page is built and tested on synthetic cluster data, because the test workspace has no classic compute. Check it against your own data before you rely on it.
- There are no pages for model serving, vector search, apps or Lakebase. Their usage appears on Other Products.
- There is no per-user view of SQL warehouse spend. `system.billing.attributed_cost` is not used.
- The first load after the warehouse has been idle takes about 15 seconds. Later loads take two to five seconds.
- The layout is designed for screens 1,280 px wide or more.

## Cleanup

Remove the dashboard and the job:

```bash
databricks bundle destroy -t prod \
  --var="warehouse_id=<warehouse-id>" --var="catalog=<catalog>" --var="schema=<schema>"
```

The summary tables stay. To remove them:

```sql
DROP SCHEMA <catalog>.<schema> CASCADE;
```

## Files

| File | Purpose |
|---|---|
| `databricks-spend-dashboard.lvdash.json` | The dashboard. |
| `databricks.yml` | The bundle: dashboard, refresh job and variables. |
| `sql/00_setup.sql` to `sql/40_assert.sql` | The job steps, in the order they run. |
