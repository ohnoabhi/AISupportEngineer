\set ON_ERROR_STOP on
BEGIN;
\i sql/schema.sql
\copy support.customers FROM 'support/customers.csv' WITH (FORMAT csv, HEADER true)
\copy support.orders FROM 'support/orders.csv' WITH (FORMAT csv, HEADER true)
\copy support.payments FROM 'support/payments.csv' WITH (FORMAT csv, HEADER true)
\copy support.incidents FROM 'support/incidents.csv' WITH (FORMAT csv, HEADER true)
\copy support.tickets FROM 'support/tickets.csv' WITH (FORMAT csv, HEADER true)
\copy support.logs FROM 'support/logs.csv' WITH (FORMAT csv, HEADER true)
\i sql/migrations/001_investigations.sql
\i sql/migrations/002_investigation_reviews.sql
COMMIT;
