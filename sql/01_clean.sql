-- Expects raw tables: orders_raw, stores, cost_sheet, rider_cost, experiment
CREATE OR REPLACE TABLE orders_std AS
SELECT * REPLACE (
  CASE lower(trim(city)) WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai' WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city),
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
   + CASE WHEN source_system='legacy_pos' THEN INTERVAL '330 minutes' ELSE INTERVAL '0 minutes' END AS ts_ist
FROM orders_raw;

CREATE OR REPLACE TABLE dedup AS
SELECT * FROM orders_std QUALIFY row_number() OVER (PARTITION BY order_id,status ORDER BY source_system)=1;

CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;

-- One row per delivered order; refunds (order_id + '-R') attached to the parent, so they take the parent's time
CREATE OR REPLACE TABLE fact AS
SELECT o.order_id,o.customer_id,o.store_id,o.city,o.ts_ist,o.gmv,o.discount,o.delivery_fee,
  o.promised_minutes,o.delivered_minutes,
  coalesce(-r.gmv,0) AS refund_gmv,
  hour(o.ts_ist)<4 AS is_night,
  o.ts_ist>=TIMESTAMP '2026-09-28' AS since_launch,
  e.experiment_group,
  (SELECT gross_margin_on_goods FROM cost_sheet)*(o.gmv-o.discount)+o.delivery_fee AS net_revenue,
  c.rider_cost_per_order AS rider_cost,
  (SELECT packaging_cost_per_order FROM cost_sheet) AS packaging
FROM clean o
LEFT JOIN clean r ON r.status='REFUNDED' AND r.order_id=o.order_id||'-R'
LEFT JOIN rider_cost c ON c.hour=hour(o.ts_ist)
LEFT JOIN experiment e ON e.customer_id=o.customer_id
WHERE o.status='DELIVERED';

-- Night store cost: every night-enabled store x every night since launch, whether or not it had orders
CREATE OR REPLACE TABLE store_night AS
SELECT s.store_id,s.city,d.night::DATE AS night,(SELECT night_store_cost_per_store_per_night_inr FROM cost_sheet) AS cost
FROM stores s, range(TIMESTAMP '2026-09-28', (SELECT max(ts_ist)::DATE FROM fact)+INTERVAL 1 DAY, INTERVAL 1 DAY) d(night)
WHERE s.night_enabled;
