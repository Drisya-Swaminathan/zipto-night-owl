# Answer table

Run after `sql/01_clean.sql`.

## Q1

| delivered_orders   |
|:-------------------|
| 316981             |

```sql
SELECT count(*) AS delivered_orders FROM fact;
```

## Q2

| city      | gmv         | refunds   | net_gmv     |
|:----------|:------------|:----------|:------------|
| Bengaluru | 32768928.7  | 645156.96 | 32123771.74 |
| Mumbai    | 29750190.0  | 586162.51 | 29164027.49 |
| Gurugram  | 17351666.92 | 334294.26 | 17017372.66 |
| Hyderabad | 17133019.82 | 317167.3  | 16815852.52 |

```sql
SELECT city, round(sum(gmv),2) gmv, round(sum(refund_gmv),2) refunds, round(sum(gmv-refund_gmv),2) net_gmv FROM fact WHERE since_launch GROUP BY 1 ORDER BY net_gmv DESC;
```

## Q3

| night_orders   | all_orders   | night_pct   |
|:---------------|:-------------|:------------|
| 29343.0        | 173726.0     | 16.89       |

```sql
SELECT count(*) FILTER(is_night) night_orders, count(*) all_orders, round(100.0*avg(is_night::INT),3) night_pct FROM fact WHERE since_launch;
```

## Q4

| is_night   | aov    |
|:-----------|:-------|
| True       | 475.08 |
| False      | 575.3  |

```sql
SELECT is_night, round(avg(gmv),2) aov FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5

| is_night   | on_time_pct   |
|:-----------|:--------------|
| True       | 80.312        |
| False      | 66.584        |

```sql
SELECT is_night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),3) on_time_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6

| is_night   | n      | cm_per_order   | cm_after_refund_margin   |
|:-----------|:-------|:---------------|:-------------------------|
| True       | 29343  | -21.522        | -24.363                  |
| False      | 144383 | 97.174         | 94.883                   |

```sql
WITH a AS (SELECT is_night,count(*) n,sum(net_revenue-rider_cost-packaging) v FROM fact WHERE since_launch GROUP BY 1)
SELECT is_night, n, round((v-CASE WHEN is_night THEN (SELECT sum(cost) FROM store_night) ELSE 0 END)/n,3) cm_per_order,
 round((v-CASE WHEN is_night THEN (SELECT sum(cost) FROM store_night) ELSE 0 END
   -(SELECT 0.22*sum(refund_gmv) FROM fact f WHERE since_launch AND f.is_night=a.is_night))/n,3) cm_after_refund_margin
FROM a ORDER BY 1 DESC;
```

## Q7

| city      | n     | cm_per_night_order   |
|:----------|:------|:---------------------|
| Hyderabad | 5061  | -52.143              |
| Gurugram  | 5239  | -50.655              |
| Mumbai    | 8973  | -9.408               |
| Bengaluru | 10070 | -1.769               |

```sql
WITH o AS (SELECT city,count(*) n,sum(net_revenue-rider_cost-packaging) v FROM fact WHERE since_launch AND is_night GROUP BY 1),
 s AS (SELECT city,sum(cost) c FROM store_night GROUP BY 1)
SELECT city,n,round((v-c)/n,3) cm_per_night_order FROM o JOIN s USING(city) ORDER BY 3;
```

## Q8

| night_customers   | repeaters   | repeat_pct   |
|:------------------|:------------|:-------------|
| 8968.0            | 7687.0      | 85.716       |

```sql
SELECT count(*) night_customers, count(*) FILTER(n>=2) repeaters, round(100.0*count(*) FILTER(n>=2)/count(*),3) repeat_pct
FROM (SELECT customer_id,count(*) n FROM fact WHERE since_launch AND is_night GROUP BY 1);
```

## Q9

| is_night   | refund_rate_pct   |
|:-----------|:------------------|
| True       | 2.719             |
| False      | 1.81              |

```sql
SELECT is_night, round(100.0*sum(refund_gmv)/sum(gmv),3) refund_rate_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10

| duplicate_rows   |
|:-----------------|
| 3702             |

```sql
SELECT (SELECT count(*) FROM orders_std)-(SELECT count(*) FROM dedup) AS duplicate_rows;
```

## Q11

| utc_rows   |
|:-----------|
| 102224     |

```sql
SELECT count(*) AS utc_rows FROM orders_raw WHERE source_system='legacy_pos';
```

## Q12

| g             | users   | orders   | per_user           | lift_pct   |
|:--------------|:--------|:---------|:-------------------|:-----------|
| control       | 20902   | 13589    | 0.6501291742416994 | 0.0        |
| free_delivery | 21098   | 15754    | 0.74670584889563   | 14.855     |

```sql
WITH u AS (SELECT experiment_group g,count(*) users FROM experiment GROUP BY 1),
 n AS (SELECT experiment_group g,count(*) orders FROM fact WHERE since_launch AND is_night GROUP BY 1),
 t AS (SELECT g,users,orders,orders*1.0/users per_user FROM u JOIN n USING(g))
SELECT *, round(100*(per_user/(SELECT per_user FROM t WHERE g='control')-1),3) lift_pct FROM t ORDER BY g;
```
