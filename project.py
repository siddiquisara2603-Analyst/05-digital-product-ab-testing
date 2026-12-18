import math
import numpy as np
import pandas as pd
from common import clean, inject_errors, safe_div
CONFIG={"title":"Digital Product User Behavior & Testing Analytics","subtitle":"User-level conversion, purchase funnel, experiment and D7 retention","fact_file":"events.csv","dim_file":"users.csv","key":"event_id","filter":"platform","chart":"Unique users at each funnel stage"}
STAGES=["view","add_to_cart","checkout","purchase"]
def generate():
    rng=np.random.default_rng(46)
    nusers=1000
    d=pd.DataFrame({"user_id":np.arange(501,501+nusers),"platform":rng.choice(["Web","Mobile"],nusers),"assigned_variant":rng.choice(["A","B"],nusers)})
    rows=[]
    for u in d.itertuples(index=False):
        day=pd.Timestamp("2025-11-01")+pd.Timedelta(days=int(rng.integers(0,20)))
        stage_count=1
        for p in [.50 if u.assigned_variant=="A" else .57,.65,.7]:
            if rng.random()<p: stage_count+=1
            else: break
        for stage in STAGES[:stage_count]:
            rows.append([len(rows)+1,u.user_id,day,u.assigned_variant,int(stage=="purchase"),stage])
        if rng.random()<.31:
            rows.append([len(rows)+1,u.user_id,day+pd.Timedelta(days=7),u.assigned_variant,0,"view"])
    f=pd.DataFrame(rows,columns=["event_id","user_id","event_date","variant","converted","stage"])
    return inject_errors(f,"event_id","user_id"),d
def prepare(f,d):
    assignment=f.user_id.map(d.set_index("user_id").assigned_variant)
    a,r,q=clean(f,d,"event_id","user_id","event_date",["converted"],lambda x:{"invalid_variant":~x.variant.isin(["A","B"])|x.variant.ne(assignment),"invalid_stage":~x.stage.isin(STAGES),"invalid_conversion":~x.converted.isin([0,1])|x.converted.ne(x.stage.eq("purchase").astype(int))})
    return a,r,q
def analyze(a):
    users=a.groupby(["user_id","variant"]).agg(converted=("converted","max"),first_date=("event_date","min")).reset_index()
    rates=users.groupby("variant").converted.agg(["sum","count","mean"]).rename(columns={"sum":"conversions","count":"users","mean":"conversion_rate"}).reset_index()
    rates["conversion_pct"]=(100*rates.conversion_rate).round(2)
    stats={}
    for v in ["A","B"]:
        subset=users[users.variant.eq(v)]
        stats[v]=(int(subset.converted.sum()),len(subset))
    xa,na=stats["A"]; xb,nb=stats["B"]; pa=safe_div(xa,na); pb=safe_div(xb,nb)
    pooled=safe_div(xa+xb,na+nb)
    se=math.sqrt(pooled*(1-pooled)*(safe_div(1,na)+safe_div(1,nb)))
    z=safe_div(pb-pa,se); pvalue=math.erfc(abs(z)/math.sqrt(2)) if na and nb and se else None
    experiment=pd.DataFrame([{"a_users":na,"b_users":nb,"a_conversion_pct":round(100*pa,3),"b_conversion_pct":round(100*pb,3),"lift_percentage_points":round(100*(pb-pa),3),"two_sided_z_p_value":pvalue,"method":"pooled two-proportion z test; exploratory"}])
    funnel=pd.DataFrame([{"stage":s,"unique_users":int(a.loc[a.stage.eq(s),"user_id"].nunique())} for s in STAGES])
    e=a.merge(users[["user_id","first_date"]],on="user_id")
    retained=e.loc[(e.event_date-e.first_date).dt.days.eq(7),"user_id"].unique()
    retention=users.assign(day7_active=users.user_id.isin(retained)).groupby("variant").day7_active.agg(["sum","count","mean"]).rename(columns={"sum":"retained_users","count":"users","mean":"retention_rate"}).reset_index()
    return [{"label":"Unique users","value":len(users)},{"label":"Purchasers","value":int(users.converted.sum())},{"label":"Conversion","value":round(100*float(users.converted.mean()),2),"unit":"%"},{"label":"D7 retention","value":round(100*safe_div(len(retained),len(users)),2),"unit":"%"},{"label":"B vs A lift","value":round(100*(pb-pa),2),"unit":" pp"}],funnel.rename(columns={"stage":"label","unique_users":"value"}),{"funnel":funnel,"variant_conversion":rates.round(4),"experiment_test":experiment.round(5),"day7_retention":retention.round(4)}
def verify(t,a,sql,reports):
    t.assertEqual(int(sql.unique_users.iloc[0]),a.user_id.nunique())
    t.assertEqual(int(sql.purchasers.iloc[0]),a.loc[a.converted.eq(1),"user_id"].nunique())
    t.assertTrue(reports["funnel"].unique_users.diff().dropna().le(0).all())
