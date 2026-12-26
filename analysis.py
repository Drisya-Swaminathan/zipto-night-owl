"""python analysis.py <raw_data_dir> : unit economics, experiment readout, bonus analyses."""
import sys, numpy as np, pandas as pd
from scipy import stats
R = sys.argv[1] if len(sys.argv) > 1 else 'raw'
f = pd.read_parquet('data/orders_clean.parquet'); sn = pd.read_parquet('data/store_night.parquet')
e = pd.read_csv(f'{R}/experiment_assignment.csv'); c = pd.read_csv(f'{R}/customers.csv', parse_dates=['signup_date'])
f['night'] = f.ts_ist.dt.hour < 4
f['cm_var'] = f.net_revenue - f.rider_cost - f.packaging
L = pd.Timestamp('2026-09-28'); post = f[f.ts_ist >= L].copy()
post['band'] = pd.cut(post.ts_ist.dt.hour, [-1,3,5,11,16,21,23], labels=['00-04','04-06','06-12','12-17','17-22','22-24'])
g = post.groupby(['city','band'], observed=True).agg(orders=('order_id','size'), var=('cm_var','sum')).reset_index()
store = sn.groupby('city').cost.sum()
g['cm_order'] = (g['var'] - np.where(g.band=='00-04', g.city.map(store), 0)) / g.orders
print(g.pivot(index='band', columns='city', values='cm_order').round(1))
allb = post.groupby('band', observed=True).cm_var.agg(['size','sum']); allb.loc['00-04','sum'] -= sn.cost.sum(); print((allb['sum']/allb['size']).round(1))
n = post[post.night]
print('night cm total', n.cm_var.sum()-sn.cost.sum(), 'var/order', n.cm_var.mean(), 'fee', n.groupby('experiment_group')[['cm_var','gmv','discount','delivery_fee']].mean())
s = n.groupby('store_id').cm_var.agg(['size','sum','mean']); s['per_night']=s['size']/56; s['breakeven']=2300/s['mean']; s['profit']=s['sum']-56*2300; print(s.round(1).to_string())
n['wk']=(n.ts_ist-L).dt.days//7
w=n.groupby('wk').cm_var.agg(['size','sum']); w['cm']=(w['sum']-16*7*2300)/w['size']; print(w.round(1))
# ---- experiment (user level, intention to treat)
u = e.merge(c, on='customer_id')
def agg(d, p): 
    a = d.groupby('customer_id').agg(**{p+'n':('order_id','size'), p+'gmv':('gmv','sum'), p+'m':('cm_var','sum')}); return a
for d,p in [(post[post.night],'n_'),(post[~post.night],'d_'),(f[f.ts_ist<L],'pre_')]:
    u = u.join(agg(d,p), on='customer_id')
u = u.fillna({k:0 for k in u.columns if k.startswith(('n_','d_','pre_'))})
u['conv']=(u.n_n>0).astype(float); u['tm']=u.n_m+u.d_m; u['tn']=u.n_n+u.d_n
T=u[u.experiment_group=='free_delivery']; C=u[u.experiment_group=='control']
chi=stats.chisquare([len(T),len(C)]); print('SRM p',chi.pvalue)
print('city p', stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group))[1])
u['age']=(L-u.signup_date).dt.days
rows=[]
def diff(name,a,b):
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    rows.append((name,b.mean(),a.mean(),d,d-1.96*se,d+1.96*se,100*d/b.mean(),2*stats.norm.sf(abs(d/se))))
for k in ['age','pre_n','pre_gmv','conv','n_n','n_m','d_n','tn','tm']: 
    diff(k, u.loc[T.index,k], u.loc[C.index,k])
def ratio(name,num,den):
    st=[]
    for d in (C,T):
        x,y=d[num],d[den]; r=x.sum()/y.sum(); st.append((r, ((x-r*y).var()/len(d))/y.mean()**2))
    d=st[1][0]-st[0][0]; se=np.sqrt(st[0][1]+st[1][1])
    rows.append((name,st[0][0],st[1][0],d,d-1.96*se,d+1.96*se,100*d/st[0][0],2*stats.norm.sf(abs(d/se))))
ratio('night_aov','n_gmv','n_n'); ratio('night_var_cm_per_order','n_m','n_n')
res=pd.DataFrame(rows,columns=['metric','control','free','diff','lo','hi','lift_pct','p']); print(res.round(4).to_string(index=False)); res.to_csv('data/experiment_results.csv',index=False)
wk=[]
for k,d in n.groupby('wk'):
    cnt=d.groupby('customer_id').size(); a=T.customer_id.map(cnt).fillna(0); b=C.customer_id.map(cnt).fillna(0)
    df=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b)); wk.append((k+1,100*df/b.mean(),100*(df-1.96*se)/b.mean(),100*(df+1.96*se)/b.mean()))
wk=pd.DataFrame(wk,columns=['week','lift_pct','lo','hi']); print(wk.round(1)); wk.to_csv('data/experiment_weekly.csv',index=False)
sl=stats.linregress(wk.week,wk.lift_pct); print('novelty slope',sl.slope,sl.pvalue)
# ---- bonus: night vs other users' day orders (DiD)
u['nu']=u.n_n>0
x=u.groupby('nu').apply(lambda d: pd.Series({'pre_wk':d.pre_n.mean()/8,'post_day_wk':d.d_n.mean()/8})); print(x)
# ---- bonus: forecast (day-of-week mean of last 4 weeks), backtest on last 2
daily=n.groupby(n.ts_ist.dt.normalize()).size()
def fc(h,steps): 
    m=h[-28:].groupby(h[-28:].index.dayofweek).mean(); idx=pd.date_range(h.index[-1]+pd.Timedelta(days=1),periods=steps); return pd.Series(m.reindex(idx.dayofweek).values,idx)
b=fc(daily[:-14],14); print('backtest MAPE',(abs(b-daily[-14:])/daily[-14:]).mean())
F=fc(daily,28); F.rename('forecast').rename_axis('date').to_csv('data/forecast.csv'); print(F.resample('7D').sum(), (n.groupby('wk').size()))
# ---- scenario: everyone pays Rs 25 (control-group rate and margin, scaled to all assigned users), 8 weeks
share = e.experiment_group.eq('control').sum()/len(e)
ctl = n[n.experiment_group=='control']
sc = ctl.groupby('city').agg(o=('order_id','size'), v=('cm_var','sum'))/share
sc['fixed'] = sn.groupby('city').cost.sum(); sc['profit'] = sc.v - sc.fixed
sc['actual'] = n.groupby('city').cm_var.sum() - sc.fixed
print(sc.round(0), sc[['profit','actual']].sum())
allfree = n[n.experiment_group=='free_delivery'].cm_var.sum()/(1-share) - sn.cost.sum(); print('all free', allfree)
w = pd.read_csv(f'{R}/orders.csv', usecols=['order_id','status','created_at','is_test'])
w = w[(w.status=='DELIVERED') & ~w.is_test].drop_duplicates('order_id')  # any copy
raw = pd.to_datetime(pd.read_csv(f'{R}/orders.csv',usecols=['created_at']).created_at.str.replace('T',' ').str.rstrip('Z'))
x = raw.loc[w.index]; x = x[x>=L]; print('night share if UTC not converted', (x.dt.hour<4).mean())
print('empty store-nights', len(sn)-n.groupby(['store_id',n.ts_ist.dt.date]).ngroups)
