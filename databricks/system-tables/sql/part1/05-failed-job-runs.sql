-- Failed job runs in the last 30 days, with their duration.
WITH latest_jobs AS (
  SELECT job_id, name FROM system.lakeflow.jobs
  QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) = 1
),
runs AS (
  SELECT job_id, run_id, MAX(result_state) AS result_state, MAX(termination_code) AS termination_code,
         MIN(period_start_time) AS started, MAX(period_end_time) AS ended
  FROM system.lakeflow.job_run_timeline
  WHERE period_start_time >= date_sub(current_date(), 30)
  GROUP BY job_id, run_id
)
SELECT j.name AS job, r.started, r.result_state, r.termination_code,
       ROUND(TIMESTAMPDIFF(SECOND, r.started, r.ended) / 60, 1) AS minutes
FROM runs r LEFT JOIN latest_jobs j USING (job_id)
WHERE r.result_state IN ('ERROR', 'FAILED', 'TIMED_OUT')
ORDER BY r.started DESC
LIMIT 10;
