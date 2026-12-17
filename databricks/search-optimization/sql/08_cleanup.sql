-- Cleanup: dropping the table also removes its search indexes.
DROP TABLE IF EXISTS <catalog>.<schema>.logs_<suffix>;
DROP TABLE IF EXISTS <catalog>.<schema>.scratch_<suffix>;
DROP TABLE IF EXISTS <catalog>.<schema>.scratch2_<suffix>;
DROP TABLE IF EXISTS <catalog>.<schema>.scratch3_<suffix>;
DROP FUNCTION IF EXISTS <catalog>.<schema>.rf_<suffix>;
