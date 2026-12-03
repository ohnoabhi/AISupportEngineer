CREATE SCHEMA support;
CREATE TABLE support.customers (
customer_id text PRIMARY KEY, full_name text NOT NULL, email text UNIQUE NOT NULL,
country_code char(2) NOT NULL, created_at timestamptz NOT NULL
);
CREATE TABLE support.orders (
order_id text PRIMARY KEY, customer_id text NOT NULL REFERENCES support.customers,
checkout_ref text UNIQUE NOT NULL, created_at timestamptz NOT NULL,
status text NOT NULL CHECK (status IN ('creation_pending','payment_pending','confirmed','shipped','processing','returned')),
product_name text NOT NULL, total_minor integer NOT NULL CHECK (total_minor > 0),
currency char(3) NOT NULL CHECK (currency = 'USD'),
UNIQUE (order_id, customer_id), UNIQUE (order_id, total_minor, currency)
);
CREATE TABLE support.payments (
payment_id text PRIMARY KEY, order_id text NOT NULL, provider_ref text UNIQUE NOT NULL,
event_at timestamptz NOT NULL, status text NOT NULL CHECK (status IN ('captured','authorized','declined','pending','refund_pending')),
amount_minor integer NOT NULL CHECK (amount_minor > 0), currency char(3) NOT NULL,
FOREIGN KEY (order_id, amount_minor, currency) REFERENCES support.orders (order_id, total_minor, currency)
);
CREATE TABLE support.incidents (
incident_id text PRIMARY KEY, service text NOT NULL, started_at timestamptz NOT NULL,
ended_at timestamptz NOT NULL CHECK (ended_at > started_at), summary text NOT NULL
);
CREATE TABLE support.tickets (
ticket_id text PRIMARY KEY, customer_id text NOT NULL REFERENCES support.customers,
order_id text, created_at timestamptz NOT NULL, channel text NOT NULL,
subject text NOT NULL, body text NOT NULL,
FOREIGN KEY (order_id, customer_id) REFERENCES support.orders (order_id, customer_id)
);
CREATE TABLE support.logs (
log_id text PRIMARY KEY, order_id text NOT NULL REFERENCES support.orders,
incident_id text REFERENCES support.incidents, event_at timestamptz NOT NULL,
service text NOT NULL, level text NOT NULL CHECK (level IN ('INFO','WARN','ERROR')),
event text NOT NULL, message text NOT NULL
);
CREATE INDEX orders_customer_idx ON support.orders (customer_id);
CREATE INDEX tickets_customer_idx ON support.tickets (customer_id);
CREATE INDEX payments_order_time_idx ON support.payments (order_id, event_at);
CREATE INDEX logs_order_time_idx ON support.logs (order_id, event_at);
CREATE INDEX logs_incident_idx ON support.logs (incident_id);
