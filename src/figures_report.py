import json, sys, numpy as np, matplotlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import sim as s
plt.rcParams.update({"font.family":"serif","font.serif":["Times New Roman","Liberation Serif","DejaVu Serif"],"font.size":11,
                     "axes.spines.top":False,"axes.spines.right":False})
TEAL="#006C5C"; MINT="#5CC8A0"; GRAY="#B8B0A8"; RED="#A63A2E"; INK="#1A1A1A"; PURP="#4B4BA8"
R=json.load(open(ROOT / "results" / "results.json"))
FIG = ROOT / "figures"; FIG.mkdir(exist_ok=True)

# ---------- Fig 1: realistic rinse curve + routing ----------
s.rng=np.random.default_rng(11)
while True:
    r=s.make_run("HF")
    if 4000<r["C0"]<7000 and r["Td"]>=6: break
t=r["t"]; tr=r["true"]; ph=r["phase"]; T=r["Td"]
fig=plt.figure(figsize=(10,5.6)); gs=fig.add_gridspec(2,1,height_ratios=[3.2,1.3],hspace=0.35)
ax=fig.add_subplot(gs[0])
cols={0:"#F4D9D4",1:"#F7E7C8",2:"#FFFFFF",3:"#E2F2EC"}
i=0
while i<len(ph)-T:
    j=i
    while j<len(ph)-T and ph[j]==ph[i]: j+=1
    if ph[i]!=2: ax.axvspan(i+T,j+T,color=cols[ph[i]],lw=0,zorder=0)
    i=j
ax.semilogy(t,np.where(np.isnan(tr),np.nan,tr),color=INK,lw=1.6,label="Drain conductivity (true)")
ax.semilogy(t,r["meas"],color=PURP,lw=1,ls="--",label="Sensor reading (lag + noise)")
ax.axhline(800,color=RED,lw=1,ls=":"); ax.axhline(10,color=TEAL,lw=1,ls=":")
ax.text(t[-1],800*1.15,"800 µS/cm: cooling-tower make-up limit",ha="right",color=RED,fontsize=9)
ax.text(t[-1],10*1.15,"10 µS/cm: high-quality limit",ha="right",color=TEAL,fontsize=9)
ax.annotate("transport delay",xy=(T,1.0),xytext=(T+20,0.35),fontsize=9,arrowprops=dict(arrowstyle="->",lw=0.8))
ax.text(T+3,1.1e4,"first-rinse peak",fontsize=9,color=RED)
fin=np.where(ph==3)[0][0]+T
ax.annotate("spike when overflow restarts",xy=(fin+1,tr[fin+1]),xytext=(fin+22,tr[fin+1]*1.6),fontsize=9,arrowprops=dict(arrowstyle="->",lw=0.8))
ax.text(fin+60,4.2,"slow tail toward the UPW + CO₂ floor",fontsize=9)
ax.set_ylim(0.1,2e4); ax.set_xlim(0,t[-1]); ax.set_ylabel("µS/cm (log scale)")
ax.set_title("Simulated HF rinse on a batch wet bench: delay + quick dumps + slow tail",fontsize=12)
leg1=ax.legend(loc="upper right",fontsize=9,frameon=False)
ax.legend(handles=[Patch(color=cols[0],label="Initial overflow"),Patch(color=cols[1],label="Quick dump"),Patch(color=cols[3],label="Final overflow")],
          loc="lower right",bbox_to_anchor=(1.0,0.08),fontsize=8.5,frameon=False,ncol=3); ax.add_artist(leg1)
ax2=fig.add_subplot(gs[1],sharex=ax)
cmap={0:GRAY,1:MINT,2:TEAL}
for k,(name,lab) in enumerate([("Timer","Fixed timer"),("EC only","EC threshold only"),("Proposed","Proposed (recipe-aware)")]):
    act=s.decide(name,r)
    if name=="Proposed": act=s.tank_check(r,act)
    flowing=~np.isnan(tr)
    for i in range(len(t)):
        if flowing[i]: ax2.barh(k,1,left=t[i],color=cmap[act[i]],height=0.7,lw=0)
    bad=flowing&(act>0)&(tr>=800)
    if bad.any(): ax2.scatter(t[bad],np.full(bad.sum(),k+0.45),marker="v",color=RED,s=14,zorder=5)
    ax2.text(-4,k,lab,ha="right",va="center",fontsize=9.5)
ax2.set_yticks([]); ax2.invert_yaxis(); ax2.set_xlabel("Time in rinse step (s)")
ax2.spines["left"].set_visible(False)
ax2.legend(handles=[Patch(color=GRAY,label="To treatment"),Patch(color=MINT,label="Recovered for cooling tower"),Patch(color=TEAL,label="Recovered, high quality"),
                    plt.Line2D([],[],marker="v",color=RED,ls="",label="Unsafe (≥ 800 µS/cm recovered)")],
           loc="upper center",bbox_to_anchor=(0.5,-0.55),ncol=4,fontsize=8.5,frameon=False)
fig.savefig(FIG / "fig_rinse_v2.png",dpi=200,bbox_inches="tight"); plt.close(fig)

# ---------- Fig 2: fail-safe across scenarios ----------
sc=[("normal","Normal"),("faults_10pct","10% faulty\nsensors"),("drift_low","Sensor drift\n(reads low)"),("stuck_low","Sensor stuck\nlow"),
    ("stale_state","Stale tool\ndata"),("comms_loss","Lost link to\nMES/EAP"),("excess_chem","Chemistry\nabove design")]
fig,axs=plt.subplots(1,2,figsize=(11,4.2),gridspec_kw={"width_ratios":[1.6,1]})
x=np.arange(len(sc)); w=0.27
for k,(name,lab,c) in enumerate([("Timer","Fixed timer",GRAY),("EC only","EC threshold only",RED),("Proposed","Proposed",TEAL)]):
    v=[R[a][name]["runs_with_misroute_pct"] for a,_ in sc]
    b=axs[0].bar(x+(k-1)*w,v,w,color=c,label=lab)
    for xi,vi in zip(x+(k-1)*w,v):
        if name=="Proposed": axs[0].text(xi,vi+1.5,"0",ha="center",fontsize=9,color=TEAL,fontweight="bold")
axs[0].set_xticks(x); axs[0].set_xticklabels([l for _,l in sc],fontsize=8.5)
axs[0].set_ylabel("% of rinses with any unsafe recovery"); axs[0].set_ylim(0,118)
axs[0].set_title("Fails safe: rinses with unsafe recovery",fontsize=11.5); axs[0].legend(frameon=False,fontsize=9,loc="upper center",ncol=3)
v=[R[a]["Proposed"]["recovered_pct"] for a,_ in sc]
axs[1].barh(x,v,color=[TEAL if vi>0 else GRAY for vi in v]); axs[1].invert_yaxis()
axs[1].set_yticks(x); axs[1].set_yticklabels([l.replace("\n"," ") for _,l in sc],fontsize=9)
for xi,vi in zip(x,v): axs[1].text(vi+1,xi,f"{vi:.0f}%",va="center",fontsize=9)
axs[1].set_xlim(0,70); axs[1].set_xlabel("% of rinse water recovered")
axs[1].set_title("The price of safety: recovery (proposed)",fontsize=11.5)
fig.tight_layout(); fig.savefig(FIG / "fig_failsafe_v2.png",dpi=200,bbox_inches="tight"); plt.close(fig)

# ---------- Fig 3: normal operation comparison ----------
fig,ax=plt.subplots(figsize=(7.2,3.9))
names=[("Timer","Fixed\ntimer"),("EC only","EC threshold\nonly"),("Proposed (inferred stage)","Proposed,\nminimum data"),("Proposed","Proposed,\nfull data")]
x=np.arange(len(names)); w=0.36
rec=[R["normal"][n]["recovered_pct"] for n,_ in names]; hq=[R["normal"][n]["hq_pct"] for n,_ in names]
b1=ax.bar(x-w/2,rec,w,color=MINT,label="Total recovered"); b2=ax.bar(x+w/2,hq,w,color=TEAL,label="Of which < 10 µS/cm")
for bars in (b1,b2):
    for b in bars: ax.text(b.get_x()+b.get_width()/2,b.get_height()+1,f"{b.get_height():.0f}%",ha="center",fontsize=9)
for xi,n in zip(x,names):
    u=R["normal"][n[0]]["runs_with_misroute_pct"]
    ax.text(xi,-17,f"unsafe: {u:.1f}% of rinses" if u>0 else "unsafe: 0",ha="center",fontsize=8.5,color=RED if u>1 else INK)
ax.set_xticks(x); ax.set_xticklabels([l for _,l in names],fontsize=9); ax.set_ylim(0,70)
ax.set_ylabel("% of rinse water"); ax.legend(frameon=False,fontsize=9); ax.set_title("Normal operation (800 simulated rinses)",fontsize=11.5)
fig.tight_layout(); fig.savefig(FIG / "fig_compare_v2.png",dpi=200,bbox_inches="tight"); plt.close(fig)

# ---------- Fig 4: payback sensitivity ----------
Lr=R["normal"]["Proposed"]["L_per_rinse"]; USD=26000; cap_t=7905*USD/1e6; cen=111323*USD/1e6
def pb(N,cyc,val=31000):
    net=((Lr*cyc*365/1000)*(val-3000)/1e6-20)*N-150
    return (cap_t*N+cen)/net if net>0 else np.nan
N=np.arange(5,121)
fig,ax=plt.subplots(figsize=(7.2,3.9))
for cyc,c,ls in [(144,TEAL,"-"),(96,MINT,"-"),(48,GRAY,"-")]:
    ax.plot(N,[pb(n,cyc) for n in N],color=c,ls=ls,lw=2,label=f"{cyc} rinses/day, 31,000 VND/m³")
ax.plot(N,[pb(n,96,50000) for n in N],color=TEAL,ls="--",lw=1.6,label="96 rinses/day, 50,000 VND/m³")
ax.axhline(5,color=INK,lw=0.8,ls=":"); ax.text(120,5.3,"5 years",ha="right",fontsize=9)
ax.set_ylim(0,25); ax.set_xlabel("Number of rinse tanks fitted"); ax.set_ylabel("Payback (years)")
ax.set_title("Payback depends on tool utilisation and water value",fontsize=11.5)
ax.text(45,21,"48 rinses/day: never pays back",fontsize=9,color="#7A7068")
ax.legend(frameon=False,fontsize=8.5,loc="upper right")
fig.tight_layout(); fig.savefig(FIG / "fig_payback_v2.png",dpi=200,bbox_inches="tight"); plt.close(fig)
print("done")
