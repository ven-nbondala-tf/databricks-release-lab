-- Rebuilds every dimension in full. Each SCD2 source keeps one row per change, so each dimension
-- takes the latest row per key with row_number() = 1. Uniqueness is asserted in 30_checks.sql.
-- Parameters: :catalog, :schema

CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_date') AS
SELECT
  d AS date,
  date_trunc('WEEK', d) AS week_start,
  date_trunc('MONTH', d) AS month_start,
  date_trunc('QUARTER', d) AS quarter_start,
  year(d) AS year,
  d < current_date() AS is_complete_day
FROM (SELECT explode(sequence(add_months(trunc(current_date(), 'MM'), -14), last_day(current_date()), INTERVAL 1 DAY)) AS d);

CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_workspace') AS
SELECT
  workspace_id AS workspace_key,
  workspace_id,
  coalesce(nullif(workspace_name, ''), concat('Unnamed workspace ', right(workspace_id, 4))) AS workspace_name,
  status
FROM system.access.workspaces_latest
UNION ALL
SELECT '(account)', NULL, 'Account level (no workspace)', NULL;

-- Name fallback: latest name in system.lakeflow.jobs, then the latest usage_metadata.job_name by usage_end_time, then the id.
-- name_source says which one was used: 'jobs table', 'usage' or 'id'.
CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_job') AS
WITH jobs_latest AS (
  SELECT
    concat(workspace_id, ':', job_id) AS job_key,
    workspace_id, job_id, name AS job_name,
    coalesce(run_as_user_name, creator_user_name, run_as, creator_id) AS owner,
    creator_user_name, run_as,
    delete_time IS NOT NULL AS is_deleted, delete_time, change_time
  FROM (
    SELECT *, row_number() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) AS rn
    FROM system.lakeflow.jobs
  )
  WHERE rn = 1
),
usage_latest AS (
  SELECT
    concat(workspace_id, ':', job_id) AS job_key, workspace_id, job_id, job_name, run_as
  FROM (
    SELECT workspace_id, usage_metadata.job_id AS job_id, usage_metadata.job_name AS job_name, identity_metadata.run_as AS run_as,
           row_number() OVER (PARTITION BY workspace_id, usage_metadata.job_id
                              ORDER BY (usage_metadata.job_name IS NOT NULL) DESC, usage_end_time DESC) AS rn
    FROM system.billing.usage
    WHERE usage_metadata.job_id IS NOT NULL
  )
  WHERE rn = 1
)
SELECT
  coalesce(j.job_key, u.job_key) AS job_key,
  coalesce(j.workspace_id, u.workspace_id) AS workspace_id,
  coalesce(j.job_id, u.job_id) AS job_id,
  coalesce(nullif(j.job_name, ''), nullif(u.job_name, ''), coalesce(j.job_id, u.job_id)) AS job_name,
  CASE WHEN nullif(j.job_name, '') IS NOT NULL THEN 'jobs table'
       WHEN nullif(u.job_name, '') IS NOT NULL THEN 'usage'
       ELSE 'id' END AS name_source,
  coalesce(j.owner, u.run_as) AS owner,
  j.creator_user_name, coalesce(j.run_as, u.run_as) AS run_as,
  j.is_deleted, j.delete_time, j.change_time
FROM jobs_latest j
FULL OUTER JOIN usage_latest u ON u.job_key = j.job_key;

CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_pipeline') AS
SELECT
  concat(workspace_id, ':', pipeline_id) AS pipeline_key,
  workspace_id, pipeline_id, name AS pipeline_name, pipeline_type,
  coalesce(created_by, run_as) AS owner,
  delete_time IS NOT NULL AS is_deleted, delete_time, change_time
FROM (
  SELECT *, row_number() OVER (PARTITION BY workspace_id, pipeline_id ORDER BY change_time DESC) AS rn
  FROM system.lakeflow.pipelines
)
WHERE rn = 1;

CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_cluster') AS
SELECT
  concat(workspace_id, ':', cluster_id) AS cluster_key,
  workspace_id, cluster_id, cluster_name, cluster_source, dbr_version AS runtime,
  driver_node_type, worker_node_type, auto_termination_minutes,
  owned_by AS owner,
  delete_time IS NOT NULL AS is_deleted, delete_time, change_time
FROM (
  SELECT *, row_number() OVER (PARTITION BY workspace_id, cluster_id ORDER BY change_time DESC) AS rn
  FROM system.compute.clusters
)
WHERE rn = 1;

-- system.compute.warehouses has no owner column. The owner is the latest identity_metadata.owned_by in usage.
CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_warehouse') AS
WITH owners AS (
  SELECT workspace_id, usage_metadata.warehouse_id AS warehouse_id, identity_metadata.owned_by AS owner
  FROM (
    SELECT workspace_id, usage_metadata, identity_metadata,
           row_number() OVER (PARTITION BY workspace_id, usage_metadata.warehouse_id ORDER BY usage_end_time DESC) AS rn
    FROM system.billing.usage
    WHERE usage_metadata.warehouse_id IS NOT NULL AND identity_metadata.owned_by IS NOT NULL
  )
  WHERE rn = 1
)
SELECT
  concat(w.workspace_id, ':', w.warehouse_id) AS warehouse_key,
  w.workspace_id, w.warehouse_id, w.warehouse_name, w.warehouse_type, w.warehouse_size,
  w.auto_stop_minutes, o.owner AS owner_from_billing,
  w.delete_time IS NOT NULL AS is_deleted, w.delete_time, w.change_time
FROM (
  SELECT *, row_number() OVER (PARTITION BY workspace_id, warehouse_id ORDER BY change_time DESC) AS rn
  FROM system.compute.warehouses
) w
LEFT JOIN owners o ON o.workspace_id = w.workspace_id AND o.warehouse_id = w.warehouse_id
WHERE w.rn = 1;

-- Notebook path comes from usage: latest path per notebook id by usage_end_time.
CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_notebook') AS
SELECT
  concat(workspace_id, ':', notebook_id) AS notebook_key,
  workspace_id, notebook_id, notebook_path,
  coalesce(nullif(regexp_extract(notebook_path, '([^/]+)$', 1), ''), notebook_path) AS notebook_name
FROM (
  SELECT workspace_id, usage_metadata.notebook_id AS notebook_id, usage_metadata.notebook_path AS notebook_path,
         row_number() OVER (PARTITION BY workspace_id, usage_metadata.notebook_id ORDER BY usage_end_time DESC) AS rn
  FROM system.billing.usage
  WHERE usage_metadata.notebook_id IS NOT NULL
)
WHERE rn = 1;

-- No usage table with endpoint or app names exists without extra permissions, so names come from usage_metadata.
CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_endpoint') AS
SELECT concat(workspace_id, ':', endpoint_id) AS endpoint_key, workspace_id, endpoint_id, endpoint_name
FROM (
  SELECT workspace_id, usage_metadata.endpoint_id AS endpoint_id, usage_metadata.endpoint_name AS endpoint_name,
         row_number() OVER (PARTITION BY workspace_id, usage_metadata.endpoint_id ORDER BY usage_end_time DESC) AS rn
  FROM system.billing.usage
  WHERE usage_metadata.endpoint_id IS NOT NULL
)
WHERE rn = 1;

CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_app') AS
SELECT concat(workspace_id, ':', app_id) AS app_key, workspace_id, app_id, app_name
FROM (
  SELECT workspace_id, usage_metadata.app_id AS app_id, usage_metadata.app_name AS app_name,
         row_number() OVER (PARTITION BY workspace_id, usage_metadata.app_id ORDER BY usage_end_time DESC) AS rn
  FROM system.billing.usage
  WHERE usage_metadata.app_id IS NOT NULL
)
WHERE rn = 1;

-- A user is a run_as value that contains an @. This is a rule, not a fact from the docs.
CREATE OR REPLACE TABLE IDENTIFIER(:catalog || '.' || :schema || '.dim_identity') AS
SELECT
  run_as AS identity_key,
  run_as AS identity_name,
  CASE WHEN run_as LIKE '%@%' THEN 'User' ELSE 'Service principal or other' END AS identity_type
FROM (SELECT identity_metadata.run_as AS run_as FROM system.billing.usage WHERE identity_metadata.run_as IS NOT NULL GROUP BY identity_metadata.run_as);
