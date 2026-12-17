-- Step 5: watch the build. The # Indexes section lists one index per column and mode.
DESCRIBE TABLE EXTENDED <catalog>.<schema>.logs_<suffix>;

-- Use a name from the # Indexes section. Staleness Percentage 0 means the index is up to date.
DESCRIBE INDEX <catalog>.<schema>.`<index-name>`;
