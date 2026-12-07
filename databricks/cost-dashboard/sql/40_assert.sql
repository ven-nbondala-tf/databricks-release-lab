-- Fails the job when the latest run has any FAIL check. Parameters: :catalog, :schema
SELECT assert_true(
  count(*) = 0,
  concat('Data quality failed: ', coalesce(concat_ws('; ', collect_list(concat(check_name, ' (', details, ')'))), ''))
) AS all_checks_passed
FROM IDENTIFIER(:catalog || '.' || :schema || '.dq_results')
WHERE status = 'FAIL'
  AND refresh_time = (SELECT max(refresh_time) FROM IDENTIFIER(:catalog || '.' || :schema || '.dq_results'));
