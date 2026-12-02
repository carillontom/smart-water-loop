import json, matplotlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; RES = ROOT / "results"; FIG = ROOT / "figures"; FIG.mkdir(exist_ok=True)
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.serif":["Times New Roman","Liberation Serif","DejaVu Serif"],"font.size":11,"axes.spines.top":False,"axes.spines.right":False})
TEAL="#006C5C"; MINT="#5CC8A0"; GRAY="#B8B0A8"; RED="#A63A2E"; INK="#1A1A1A"; PURP="#4B4BA8"
R=json.load(open(RES/'results.json')); E=json.load(open(RES/'energy.json')); O=json.load(open(RES/'opportunity.json'))
# ---- ladder ----
steps=[("Fixed timer","Timer"),("EC threshold","EC only"),("Engineering rules\n+ tool data","Rules (no AI)"),("AI forecast + rules\n+ tool data","Proposed")]
fig,(a1,a2)=plt.subplots(1,2,figsize=(11,4.3),gridspec_kw=dict(width_ratios=[1.25,1]))
x=range(len(steps))
tw=[R['normal'][k]['recovered_pct']-R['normal'][k]['hq_pct'] for _,k in steps]; hq=[R['normal'][k]['hq_pct'] for _,k in steps]
a1.bar(x,tw,color=MINT,label="Cooling-tower grade"); a1.bar(x,hq,bottom=tw,color=TEAL,label="High quality (< 10 µS/cm)")
for i,(_,k) in enumerate(steps): a1.text(i,R['normal'][k]['recovered_pct']+1.5,f"{R['normal'][k]['recovered_pct']:.1f}%",ha="center",fontsize=10)
a1.set_xticks(list(x)); a1.set_xticklabels([s for s,_ in steps],fontsize=9.5); a1.set_ylabel("Recovered, % of drained water"); a1.set_ylim(0,70)
a1.set_title("Recovery (normal operation)",fontsize=11); a1.legend(frameon=False,fontsize=9,loc="upper right")
worst=[max(R[sc][k]['runs_with_misroute_pct'] for sc in ["normal","faults_10pct","drift_low","stuck_low","stale_state","comms_loss","excess_chem"]) for _,k in steps]
cols=[RED if w>0 else TEAL for w in worst]
a2.bar(x,worst,color=cols)
for i,w in enumerate(worst): a2.text(i,w+2,f"{w:.1f}%" if w>0 else "0",ha="center",fontsize=10)
a2.set_xticks(list(x)); a2.set_xticklabels([s for s,_ in steps],fontsize=9.5); a2.set_ylim(0,110)
a2.set_ylabel("Rinses with unsafe recovery, %"); a2.set_title("Worst case across 7 simulated scenarios",fontsize=11)
fig.tight_layout(); fig.savefig(FIG / "fig_ladder.png",dpi=200); plt.close()
# ---- energy waterfall (96/day, mid) ----
c=E['cases']['96|mid']
items=[("Make-up water\nsupply",0.4),("Make-up\npretreatment",0.2),("Wastewater\ntreatment",1.0),("Recovery\npumping",-c['pump']),("Sensors, analyzers,\nPLC, valves",-c['fixed'])]
fig,ax=plt.subplots(figsize=(9,4.2)); run=0
for i,(lab,v) in enumerate(items):
    ax.bar(i,abs(v),bottom=run if v>0 else run+v,color=TEAL if v>0 else RED,width=0.6)
    ax.text(i,(run+v if v>0 else run)+0.05,f"{v:+.2f}",ha="center",fontsize=10); run+=v
ax.bar(len(items),run,color=PURP,width=0.6); ax.text(len(items),run+0.05,f"{run:.2f}",ha="center",fontsize=10,weight="bold")
ax.set_xticks(range(len(items)+1)); ax.set_xticklabels([l for l,_ in items]+["Net saving"],fontsize=9.5)
ax.set_ylabel("kWh per m³ recovered"); ax.set_ylim(0,1.95)
ax.set_title("Net energy per m³ recovered (central case, 40 tanks, 96 batches/day)",fontsize=11)
lo=E['cases']['96|low']['net']; hi=E['cases']['96|high']['net']
ax.text(len(items)-0.3,1.82,f"Range: {lo:.2f} – {hi:.2f} kWh/m³",ha="right",fontsize=9.5,color=INK)
fig.tight_layout(); fig.savefig(FIG / "fig_energy.png",dpi=200); plt.close()
# ---- opportunity ----
op=sorted(O['opp'],key=lambda o:o['score'])
fig,ax=plt.subplots(figsize=(9,3.8))
names=[f"{o['id']}. {o['name']}\n{o['tanks']} tanks · {o['cycles']}/day · tool data: {o['data']}" for o in op]
ax.barh(range(len(op)),[o['score'] for o in op],color=[TEAL if o['payback'] and o['payback']<15 else GRAY for o in op])
for i,o in enumerate(op):
    pb=f"payback {o['payback']:.1f} yr" if o['payback'] and o['payback']<30 else ("payback > 30 yr" if o['payback'] else "no payback")
    ax.text(o['score']+0.004,i,f"{o['score']:.2f}  ({pb})",va="center",fontsize=9.5)
ax.set_yticks(range(len(op))); ax.set_yticklabels(names,fontsize=9); ax.set_xlim(0,0.36)
ax.set_xlabel("Opportunity score = water value per year ÷ retrofit cost")
fig.tight_layout(); fig.savefig(FIG / "fig_opportunity.png",dpi=200); plt.close()
print("ok",worst)
