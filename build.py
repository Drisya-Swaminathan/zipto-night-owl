"""python build.py <raw_data_dir> : clean, answer the 12 questions, export dashboard data."""
import sys, json, duckdb, pandas as pd
R = sys.argv[1] if len(sys.argv) > 1 else 'raw'
db = duckdb.connect()
db.execute(f"CREATE TABLE orders_raw AS SELECT * FROM read_csv('{R}/orders.csv', header=true, types={{'created_at':'VARCHAR'}})")
for t, f in [('stores','stores'),('rider_cost','cost_rider_by_hour'),('experiment','experiment_assignment'),('customers','customers')]:
    db.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{R}/{f}.csv')")
db.register('cs', pd.DataFrame([json.load(open(f'{R}/cost_sheet.json'))]))
db.execute("CREATE TABLE cost_sheet AS SELECT * FROM cs")
db.execute(open('sql/01_clean.sql').read())
out = []
for i, q in enumerate([q for q in open('sql/02_questions.sql').read().split('-- Q')[1:]], 1):
    sql = q.split('\n', 1)[1].strip()
    res = db.execute(sql).df()
    out.append(f"## Q{i}\n\n{res.to_markdown(index=False, disable_numparse=True)}\n\n```sql\n{sql}\n```\n")
    print(f"Q{i}\n{res.to_string(index=False)}")
open('docs/answer_table.md','w').write('# Answer table\n\nRun after `sql/01_clean.sql`.\n\n' + '\n'.join(out))
db.execute("COPY (SELECT order_id,customer_id,store_id,city,ts_ist,gmv,discount,delivery_fee,refund_gmv,net_revenue,rider_cost,packaging,promised_minutes,delivered_minutes,experiment_group FROM fact) TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
db.execute("COPY store_night TO 'data/store_night.parquet' (FORMAT parquet)")
