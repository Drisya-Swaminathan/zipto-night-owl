-- Q1
SELECT count(*) AS delivered_orders FROM fact;
-- Q2
SELECT city, round(sum(gmv),2) gmv, round(sum(refund_gmv),2) refunds, round(sum(gmv-refund_gmv),2) net_gmv FROM fact WHERE since_launch GROUP BY 1 ORDER BY net_gmv DESC;
-- Q3
SELECT count(*) FILTER(is_night) night_orders, count(*) all_orders, round(100.0*avg(is_night::INT),3) night_pct FROM fact WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) aov FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),3) on_time_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
WITH a AS (SELECT is_night,count(*) n,sum(net_revenue-rider_cost-packaging) v FROM fact WHERE since_launch GROUP BY 1)
SELECT is_night, n, round((v-CASE WHEN is_night THEN (SELECT sum(cost) FROM store_night) ELSE 0 END)/n,3) cm_per_order,
 round((v-CASE WHEN is_night THEN (SELECT sum(cost) FROM store_night) ELSE 0 END
   -(SELECT 0.22*sum(refund_gmv) FROM fact f WHERE since_launch AND f.is_night=a.is_night))/n,3) cm_after_refund_margin
FROM a ORDER BY 1 DESC;
-- Q7
WITH o AS (SELECT city,count(*) n,sum(net_revenue-rider_cost-packaging) v FROM fact WHERE since_launch AND is_night GROUP BY 1),
 s AS (SELECT city,sum(cost) c FROM store_night GROUP BY 1)
SELECT city,n,round((v-c)/n,3) cm_per_night_order FROM o JOIN s USING(city) ORDER BY 3;
-- Q8
SELECT count(*) night_customers, count(*) FILTER(n>=2) repeaters, round(100.0*count(*) FILTER(n>=2)/count(*),3) repeat_pct
FROM (SELECT customer_id,count(*) n FROM fact WHERE since_launch AND is_night GROUP BY 1);
-- Q9
SELECT is_night, round(100.0*sum(refund_gmv)/sum(gmv),3) refund_rate_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM orders_std)-(SELECT count(*) FROM dedup) AS duplicate_rows;
-- Q11
SELECT count(*) AS utc_rows FROM orders_raw WHERE source_system='legacy_pos';
-- Q12
WITH u AS (SELECT experiment_group g,count(*) users FROM experiment GROUP BY 1),
 n AS (SELECT experiment_group g,count(*) orders FROM fact WHERE since_launch AND is_night GROUP BY 1),
 t AS (SELECT g,users,orders,orders*1.0/users per_user FROM u JOIN n USING(g))
SELECT *, round(100*(per_user/(SELECT per_user FROM t WHERE g='control')-1),3) lift_pct FROM t ORDER BY g;
