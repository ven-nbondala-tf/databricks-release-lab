-- Removes the demo objects. The test scripts already revoke their grants and delete their test identities.
DROP SCHEMA IF EXISTS <catalog>.perm_demo CASCADE;
