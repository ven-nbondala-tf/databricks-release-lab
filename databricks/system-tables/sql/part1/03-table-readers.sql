-- What reads a table: the entities that used it as a source in the last 30 days.
SELECT COALESCE(entity_type, 'not attributed') AS entity_type, COUNT(*) AS reads, MAX(event_time) AS last_read
FROM system.access.table_lineage
WHERE source_table_full_name = '<catalog>.<schema>.<table>'
  AND event_time >= date_sub(current_date(), 30)
GROUP BY COALESCE(entity_type, 'not attributed')
ORDER BY reads DESC;
