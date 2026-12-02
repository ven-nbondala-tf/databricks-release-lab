-- Pipeline update durations over the last 30 days.
WITH latest_pipelines AS (
  SELECT pipeline_id, name FROM system.lakeflow.pipelines
  QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, pipeline_id ORDER BY change_time DESC) = 1
),
updates AS (
  SELECT pipeline_id, update_id, MAX(result_state) AS result_state,
         MIN(period_start_time) AS started, MAX(period_end_time) AS ended
  FROM system.lakeflow.pipeline_update_timeline
  WHERE period_start_time >= date_sub(current_date(), 30)
  GROUP BY pipeline_id, update_id
)
SELECT p.name AS pipeline, u.started, u.result_state,
       ROUND(TIMESTAMPDIFF(SECOND, u.started, u.ended) / 60, 1) AS minutes
FROM updates u LEFT JOIN latest_pipelines p USING (pipeline_id)
ORDER BY minutes DESC
LIMIT 10;
