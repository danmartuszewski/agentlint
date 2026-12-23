CREATE TABLE orders (
  id bigint PRIMARY KEY,
  season_id integer NOT NULL,
  time_zone text NOT NULL,
  amount integer NOT NULL,
  refunded_amount integer NOT NULL DEFAULT 0,
  paid_at timestamptz NOT NULL
);

CREATE VIEW sales_daily AS
SELECT season_id,
       (paid_at AT TIME ZONE time_zone)::date AS local_date,
       amount - refunded_amount AS net_amount
FROM orders;
