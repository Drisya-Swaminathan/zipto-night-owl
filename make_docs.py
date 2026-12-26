import pandas as pd
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
S=getSampleStyleSheet(); B=S['BodyText']; B.fontSize=9; B.leading=12
P=lambda t: Paragraph(t,B); H=lambda t: Paragraph(t,S['Heading2'])
def T(rows): 
    t=Table([[P(str(c)) for c in r] for r in rows],hAlign='LEFT')
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8f4')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def doc(name,story): SimpleDocTemplate(name,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=36,bottomMargin=36).build(story)
m=[Paragraph('CFO memo: Zippto Night Owl',S['Title']),
P('<b>Decision.</b> End free night delivery now and charge Rs 25. Keep night delivery in Bengaluru and Mumbai (Mumbai on an 8-week test). Close it in Gurugram and Hyderabad.'),
H('Evidence'),
P('<b>1. Night loses money today.</b> Contribution is -Rs 21.52 per night order against +Rs 97.17 by day. Since launch (8 weeks) night lost Rs 6.32 lakh. Before the store cost each night order earns Rs 48.71; the store cost is Rs 70.23 per order.'),
P('<b>2. Free delivery does not pay back.</b> It raised night orders per user 14.9% (95% CI about 10 to 19%), but cut night contribution per user 31% (Rs 40.30 to Rs 27.82). The lift fell from 37% in week 1 to 0% in week 8.'),
P('<b>3. Two cities lack density.</b> At Rs 25, estimated 8-week results after store cost are:'),
T([['City','Estimate (Rs lakh)'],['Bengaluru','+0.73'],['Mumbai','-0.09'],['Gurugram','-2.22'],['Hyderabad','-2.09']]),
P('A store needs about 37 night orders a night to cover Rs 2,300 at the paid-delivery margin. Gurugram and Hyderabad stores take about 22-24 (about 21-22 without free delivery).'),
H('Expected effect'),
P('The plan moves 8-week night contribution from -Rs 6.32 lakh to about +Rs 0.64 lakh, a swing of about Rs 7 lakh, or roughly Rs 45 lakh a year if the run-rate holds.'),
H('Risks and how to watch them'),
P('- The Rs 25 case scales the control group to all users. Demand may react differently once customers who had free delivery lose it. Track orders per user weekly.'),
P('- The store cost is assumed fully avoidable on closure. Confirm leases and staff contracts.'),
P('- Night users in closed cities may churn. The data show no lift in their day orders from night delivery, but it cannot test what closure does.'),
P('- Mumbai is at break-even. Close it if after 8 weeks a store averages under 37 orders a night.'),
P('- Refunds are not in the cost-sheet margin. Deducting the lost goods margin makes night -Rs 24.36 per order.')]
doc('docs/CFO_memo.pdf',m)
x=pd.read_csv('data/experiment_results.csv'); wk=pd.read_csv('data/experiment_weekly.csv')
names={'age':'Days since signup','pre_n':'Pre-launch orders/user','pre_gmv':'Pre-launch GMV/user','conv':'Night conversion','n_n':'Night orders/user','n_m':'Night contribution/user (before store)','d_n':'Day orders/user','tn':'All orders/user','tm':'All contribution/user (before store)','night_aov':'Night AOV','night_var_cm_per_order':'Night contribution/order (before store)'}
et=[['Metric','Control','Free','Diff (95% CI)','p']]+[[names[r.metric],f'{r.control:.3f}',f'{r.free:.3f}',f'{r["diff"]:.3f} ({r.lo:.3f}, {r.hi:.3f})','<0.001' if r.p<.001 else f'{r.p:.3f}'] for _,r in x.iterrows()]
r=[Paragraph('Zippto Night Owl: analysis report',S['Title']),H('M1 Data quality'),
T([['Issue','Rows affected','Fix'],
['Duplicate (order_id, status) rows, incl. app/POS copies','3,702 (1,133 byte-identical)','Keep one; IST times match in every pair'],
['City spellings (Bombay, BLR, Hyd, trailing spaces...)','102,359 raw rows','Mapped to 4 cities'],
['legacy_pos timestamps in UTC','102,224 raw rows','Add 5h30m'],
['Test orders (is_test, C_TEST_QA, Rs 1)','917 raw, 900 after dedup','Removed'],
['Refunds as negative rows (id ends -R, stamped +6h)','10,128 raw, 10,005 clean','Joined to parent; take parent time'],
['Cancelled orders','8,661 clean','Excluded']]),
P('Counts: 340,249 raw, 336,547 after dedup, 335,647 after test removal, 316,981 delivered orders. Without the UTC fix the night share since launch would read 13.7% instead of 16.9%.'),
H('M2 Unit economics since launch (Rs per order)'),
P('Net revenue = 22% x (GMV - discount) + delivery fee; less rider cost, Rs 7 packaging and, for night, Rs 2,300 per night-enabled store per night (16 stores x 56 nights).'),
T([['Hour band','Bengaluru','Mumbai','Gurugram','Hyderabad','All'],['00-04','-1.8','-9.4','-50.7','-52.1','-21.5'],['06-12','97.7','97.6','98.1','96.9','97.6'],['12-17','99.5','98.4','99.3','98.1','98.9'],['17-22','97.0','97.7','98.0','98.0','97.6'],['22-24','88.9','90.4','90.3','91.4','90.0']]),
P('Night is not margin-positive in any city. It is positive before store cost, so the problem is order density. There are no 04:00-06:00 orders after launch.'),
H('M3 The 12 answers (queries in docs/answer_table.md)'),
T([['#','Answer'],['1','316,981 delivered orders'],['2','Net GMV: Bengaluru Rs 3,21,23,772; Mumbai Rs 2,91,64,027; Gurugram Rs 1,70,17,373; Hyderabad Rs 1,68,15,853'],['3','16.89% night'],['4','AOV: night Rs 475.08, day Rs 575.30'],['5','On time: night 80.31%, day 66.58%'],['6','Contribution/order: night -Rs 21.52, day Rs 97.17'],['7','Hyderabad (-Rs 52.14)'],['8','85.72% (7,687 of 8,968)'],['9','Refund rate: night 2.72%, day 1.81%'],['10','3,702'],['11','102,224'],['12','Control 0.6501, free 0.7467, lift +14.86%']]),
H('M4 Experiment: free night delivery vs control'),
P('Intention to treat, all 42,000 assigned users (zeros included). Split 21,098 / 20,902 (SRM p=0.34). City mix p=0.49; pre-launch orders and GMV balanced. Signup age differs by 3 days (p=0.009), too small to matter practically but noted. Welch or delta-method 95% intervals; no multiple-testing correction.'),T(et),
P('<b>Novelty effect: yes.</b> Weekly lift in night orders per user (trend -4.3 points a week, p=0.002):'),
T([['Week','Lift %','95% CI']]+[[int(a.week),f'{a.lift_pct:.1f}',f'{a.lo:.1f} to {a.hi:.1f}'] for _,a in wk.iterrows()]),
H('M7 AI judgment'),
P('AI (Claude) profiled the data and wrote the SQL, statistics, dashboard and these drafts. Checks run: duplicate pairs agree on IST time after conversion; all 10,005 refunds match a parent; 56 nights and no empty store-nights; row counts reconcile; four-week forecast backtested.'),
P('<b>Where it was wrong:</b> the first refund check assumed a refund shares its parent order_id and reported all 10,005 refunds as orphans. Inspecting the rows showed the id carries a -R suffix. Accepting the first result would have set refunds to zero and broken Q2 and Q9.'),
H('Bonus'),
P('<b>Day orders:</b> night users went from 0.432 to 0.430 day orders a week (before vs after launch), others from 0.425 to 0.430. No sign that night delivery adds day orders; groups are self-selected, so this is not causal. The experiment also shows no significant day-order effect of free delivery.'),
P('<b>Forecast:</b> about 3,570 night orders a week for the 4 weeks from 23 Nov (day-of-week average of the last 4 weeks; 2-week backtest MAPE 3.7%). It assumes current pricing and stores, and ignores holidays.')]
doc('docs/report.pdf',r)
