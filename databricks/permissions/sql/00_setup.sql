-- Demo objects for the permission tests. Replace <catalog> with your catalog.
CREATE SCHEMA IF NOT EXISTS <catalog>.perm_demo;
CREATE OR REPLACE TABLE <catalog>.perm_demo.sales (region STRING, product STRING, amount DECIMAL(10, 2));
INSERT INTO <catalog>.perm_demo.sales VALUES
  ('North', 'Laptop', 900.00), ('North', 'Phone', 500.00), ('South', 'Laptop', 950.00),
  ('South', 'Phone', 450.00), ('East', 'Tablet', 300.00), ('West', 'Monitor', 250.00);
