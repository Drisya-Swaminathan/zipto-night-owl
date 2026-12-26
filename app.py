import pandas as pd, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    f = pd.read_parquet('data/orders_clean.parquet'); sn = pd.read_parquet('data/store_night.parquet')
    h = f.ts_ist.dt.hour
    f['hour_band'] = pd.cut(h, [-1,3,5,11,16,21,23], labels=['00-04','04-06','06-12','12-17','17-22','22-24']).astype(str)
    f['week'] = (f.ts_ist.dt.normalize() - pd.to_timedelta(f.ts_ist.dt.dayofweek, unit='D')).dt.date
    f['experiment_group'] = f.experiment_group.fillna('unassigned')
    # spread each store-night's fixed cost over that night's orders
    f['night_date'] = f.ts_ist.dt.normalize()
    sn['night_date'] = pd.to_datetime(sn.night)
    f = f.merge(sn[['store_id','night_date','cost']], on=['store_id','night_date'], how='left')
    night = h.values < 4
    n = f[night].groupby(['store_id','night_date']).order_id.transform('size')
    f['store_cost'] = 0.0
    f.loc[night, 'store_cost'] = (f.loc[night, 'cost'] / n).fillna(0)
    f['margin'] = f.net_revenue - f.rider_cost - f.packaging - f.store_cost
    f['on_time'] = f.delivered_minutes <= f.promised_minutes
    return f

f = load()
st.title('Zippto Night Owl')
since = st.sidebar.checkbox('Since launch only', True)
d = f[f.ts_ist >= '2026-09-28'] if since else f
for col, label in [('city','City'),('hour_band','Hour band'),('week','Week (Monday)'),('experiment_group','Experiment group')]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()))
    if pick: d = d[d[col].isin(pick)]
if d.empty:
    st.info('No orders match these filters.'); st.stop()

rep = (d.customer_id.value_counts() >= 2).mean()
for box, (k, v) in zip(st.columns(6), [('Orders', f'{len(d):,}'), ('GMV', f'₹{d.gmv.sum()/1e5:,.1f} L'), ('AOV', f'₹{d.gmv.mean():,.0f}'),
        ('Margin/order', f'₹{d.margin.mean():,.2f}'), ('Repeat rate', f'{rep:.1%}'), ('On time', f'{d.on_time.mean():.1%}')]):
    box.metric(k, v)

def summary(x, by):
    g = x.groupby(by).agg(orders=('order_id','size'), gmv=('gmv','sum'), aov=('gmv','mean'), margin_per_order=('margin','mean'), on_time=('on_time','mean'))
    rep = x.groupby([by,'customer_id']).size().ge(2).groupby(level=0).mean()
    g['repeat_rate'] = rep * 100; g['on_time'] *= 100
    return g.round(1)

w = summary(d, 'week')
metric = st.selectbox('Weekly trend', w.columns)
st.line_chart(w[metric])

st.subheader('Drill down: city → store → orders')
st.dataframe(summary(d, 'city'), width='stretch')
city = st.selectbox('City', sorted(d.city.unique()))
dc = d[d.city == city]
st.dataframe(summary(dc, 'store_id'), width='stretch')
store = st.selectbox('Store', sorted(dc.store_id.unique()))
st.dataframe(dc[dc.store_id == store].sort_values('ts_ist', ascending=False).head(500)[['order_id','ts_ist','gmv','discount','margin','delivered_minutes','experiment_group']], hide_index=True, width='stretch')
st.caption('Margin uses the cost sheet and excludes refunds. Night store cost is spread over each store-night’s orders, so filtered views carry a proportional share. Repeat rate = share of customers with 2+ orders within the filtered set.')
