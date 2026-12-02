"""Economics, net energy balance and opportunity score. Run after sim.py and experiments.py.
Writes results/payback.json, results/energy.json, results/opportunity.json."""
import json
from pathlib import Path
RES = Path(__file__).resolve().parents[1] / "results"
R=json.load(open(RES/'results.json')); PR=json.load(open(RES/'per_recipe.json'))
USD=26000; TANK=7905; SHARED=111323; VAL=31000; OPEX_M3=3000; OPEX_T=20e6; FIX=150e6
Lr=46.2   # L recovered per rinse batch, rounded from results.json normal/Proposed L_per_rinse
# ---------- payback ----------
rows=[]
for N,cyc,val in [(10,96,31000),(20,96,31000),(40,96,31000),(80,96,31000),(40,48,31000),(40,144,31000),(80,144,31000),(40,96,50000)]:
    m3t=round(Lr*cyc*365/1000,-1); capex=(N*TANK+SHARED)*USD; net=m3t*N*(val-OPEX_M3)-OPEX_T*N-FIX
    rows.append(dict(tanks=N,batches_per_day=cyc,water_value_vnd_m3=val,m3_per_tank_yr=m3t,capex_bn_vnd=round(capex/1e9,2),net_saving_M_vnd_yr=round(net/1e6),payback_yr=round(capex/net,1) if net>0 else None))
json.dump(rows,open(RES/'payback.json','w'),indent=1)
for x in rows: print(x)
# ---------- energy ----------
rho,g=1000,9.81; H=30; eta=0.5
e_pump=rho*g*H/eta/3.6e6
P_fixed_W=dict(transmitters=40*73/2, lowrange_tx=73, toc=25, silica=100, plc_edge=150, valves=40*10)
Pw=sum(P_fixed_W.values()); kwh_fixed=Pw*8760/1000
avoid=dict(supply=0.4, pretreat=0.2)
wwt=dict(low=0.35, mid=1.0, high=4.12)
EF=0.681; PRICE=2204
E={}
for cyc in (48,96,144):
    m3=40*Lr*cyc*365/1000; fx=kwh_fixed/m3
    for k,w in wwt.items():
        gross=avoid['supply']+avoid['pretreat']+w; net=gross-e_pump-fx
        E[f"{cyc}|{k}"]=dict(m3=m3,gross=gross,pump=e_pump,fixed=fx,net=net,kwh_yr=net*m3,tco2=net*m3*EF/1000,vnd=net*m3*PRICE)
hq_m3=40*14*96*365/1000
energy=dict(e_pump=e_pump,P_fixed_W=P_fixed_W,P_total_W=Pw,kwh_fixed=kwh_fixed,cases=E,hq_m3_96=hq_m3,phase2_upper_kwh=hq_m3*9,EF=EF,PRICE=PRICE)
# rinse-end opportunity (phase 3, not claimed)
sp=R['safe_points']; ql=7.5
rinse={k:dict(save_s=max(0,v['rinse_len_median']-v['P_median']-30)) for k,v in sp.items()}
for k in rinse: rinse[k]['L']=rinse[k]['save_s']/60*ql; rinse[k]['kwh']=rinse[k]['L']/1000*9
energy['rinse_end']=rinse
json.dump(energy,open(RES/'energy.json','w'),indent=1)
for k,v in E.items(): print(k,{a:round(b,3) for a,b in v.items()})
print('fixed W',Pw,'kWh',kwh_fixed,'pump',round(e_pump,3)); print(rinse)
# ---------- opportunity ----------
L=lambda rc,s: PR[f"{rc}|{s}"]['rec']
rca_full=(L('SC1','Rules (no AI)')+L('SC2','Rules (no AI)'))/2; rca_min=(L('SC1','Rules (inferred stage)')+L('SC2','Rules (inferred stage)'))/2
hf_full=L('HF','Rules (no AI)')
C=[("A","HF batch bench cluster",16,hf_full,144,"Yes"),
   ("B","RCA batch bench cluster (SC1/SC2)",16,rca_full,144,"Yes"),
   ("C","RCA batch bench cluster",8,rca_full,96,"Yes"),
   ("D","RCA batch bench, no rinse-step data",8,rca_min,96,"No"),
   ("E","Isolated RCA bench, low utilisation",4,rca_full,48,"Yes")]
opp=[]
for cid,name,N,lr,cyc,data in C:
    capex=(N*TANK+SHARED)*USD; m3=N*lr*cyc*365/1000; gross=m3*VAL
    net=m3*(VAL-OPEX_M3)-OPEX_T*N-FIX
    opp.append(dict(id=cid,name=name,tanks=N,L_rec=lr,cycles=cyc,data=data,capex_bn=capex/1e9,m3=m3,score=gross/capex,net_M=net/1e6,payback=capex/net if net>0 else None))
json.dump(dict(opp=opp,rca_full=rca_full,rca_min=rca_min,hf_full=hf_full),open(RES/'opportunity.json','w'),indent=1)
for o in opp: print({k:(round(v,3) if isinstance(v,float) else v) for k,v in o.items()})
