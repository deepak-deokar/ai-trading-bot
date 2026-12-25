# ruff: noqa
"""Independent: 1-minute files -> own candles with pandas, own ATR, own events and outcomes. No project imports."""
import numpy as np,pandas as pd,glob,os
D=os.path.expanduser('~/TradingData/xauusd/bars_1m/'); fs=[f for f in sorted(glob.glob(D+'XAUUSD_*.npz')) if f[-10:-4]<='202012']
def rd(f):
    z=np.load(f); return pd.DataFrame({'t':z['minute_utc'],**{p:(z[f'bid_{p}']+z[f'ask_{p}'])/2 for p in('open','high','low','close')}})
m=pd.concat([rd(f) for f in fs]); ny=pd.to_datetime(m.t,unit='s',utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
m.index=ny+pd.Timedelta(hours=7)   # 17:00 New York becomes midnight
agg={'open':'first','high':'max','low':'min','close':'last'}
c=m.resample('15min').agg(agg).dropna(); h=m.resample('1h').agg(agg).dropna()
pc=h.close.shift(1).fillna(h.close); tr=np.maximum(h.high,pc)-np.minimum(h.low,pc); atr=tr.rolling(14).mean(); atr.index=atr.index+pd.Timedelta(hours=1)
end=c.index+pd.Timedelta(minutes=15); c['atr']=atr.reindex(end,method='ffill').to_numpy(); c['day']=c.index.normalize()
e=pd.read_csv(os.path.expanduser('~/TradingData/gold-conditions/moves.csv')); et=pd.to_datetime(e.closed_new_york)+pd.Timedelta(hours=7)-pd.Timedelta(minutes=15)
row=c.reindex(et.to_numpy()); prev=c.close.reindex(et.to_numpy()-np.timedelta64(60,'m')).to_numpy()
mv=row.close.to_numpy()-prev
print('moves',len(e),'missing',row.close.isna().sum(),'atr max diff',np.nanmax(abs(row.atr.to_numpy()-e.atr)),'size max diff',np.nanmax(abs(abs(mv)/row.atr.to_numpy()-e['size'])),'direction agree',(np.sign(mv)==e.d).mean())
# 60-minute outcome with usual range from the 20 earlier same-clock windows
i=c.index; ahead=pd.DataFrame({'hi':np.nan,'lo':np.nan,'cl':np.nan},index=i); H=c.high.to_numpy();L=c.low.to_numpy();C=c.close.to_numpy()
ok=np.zeros(len(c),bool); ok[:-4]=((i[4:]-i[:-4])==pd.Timedelta(hours=1))&(c.day.to_numpy()[4:]==c.day.to_numpy()[:-4])
hi=np.max([np.roll(H,-j) for j in range(1,5)],0); lo=np.min([np.roll(L,-j) for j in range(1,5)],0); cl=np.roll(C,-4)
r=pd.Series(np.where(ok,hi-lo,np.nan),index=i); u=r.groupby(i.time).transform(lambda s:s.shift(1).rolling(20,min_periods=10).mean())
a=pd.DataFrame({'cl':np.where(ok,cl,np.nan),'c':C,'u':u,'hi':hi},index=i).reindex(et.to_numpy()); g=(a.cl-a.c).to_numpy()*e.d.to_numpy(); ur=a.u.to_numpy()
st=np.where(g>=.25*ur,1,np.where(g<=-.25*ur,-1,0)); k=np.isfinite(g)&np.isfinite(ur)&e['60_state'].notna()
print('outcomes checked',k.sum(),'of',e['60_state'].notna().sum(),'agree',(st[k]==e['60_state'][k]).mean(),'| continues/reverses/neither',(st[k]==1).mean().round(4),(st[k]==-1).mean().round(4),(st[k]==0).mean().round(4))
# breakouts: far edge touched / beyond, spot check from saved edges
b=pd.read_csv(os.path.expanduser('~/TradingData/gold-conditions/breakouts.csv')); bt=pd.to_datetime(b.closed_new_york)+pd.Timedelta(hours=7)-pd.Timedelta(minutes=15)
pos=pd.Series(np.arange(len(c)),index=i).reindex(bt.to_numpy()).to_numpy(); s=np.random.default_rng(1).choice(np.flatnonzero(b['240_break'].notna()),1500,replace=False); bad=0;bq=0
for z in s:
    p=int(pos[z]); d=b.d[z]; w=slice(p+1,p+17); far=b.far_edge[z]; t=(L[w].min()<=far+1e-6) if d>0 else (H[w].max()>=far-1e-6); v=-1 if t else int((C[p+16]-b.edge[z])*d>0)
    bad+= v!=b['240_break'][z]; q=int(b.quiet_min[z]//15); bq+= abs(H[p-q:p].max()-max(b.edge[z],far))>1e-4 or abs(L[p-q:p].min()-min(b.edge[z],far))>1e-4
print('breakouts checked',len(s),'outcome mismatches',bad,'range mismatches',bq)
