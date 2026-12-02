import json, sys, numpy as np, matplotlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import sim as s
plt.rcParams.update({"font.family":"serif","font.serif":["Times New Roman","Liberation Serif","DejaVu Serif"],"font.size":10,
                     "axes.spines.top":False,"axes.spines.right":False})
TEAL="#006C5C"; MINT="#5CC8A0"; GRAY="#B8B0A8"; RED="#A63A2E"; INK="#1A1A1A"; PURP="#4B4BA8"
R=json.load(open(ROOT / "results" / "results.json"))
FIG = ROOT / "figures"; FIG.mkdir(exist_ok=True)
s.rng=np.random.default_rng(11)
while True:
    r=s.make_run("HF")
    if 4000<r["C0"]<7000 and r["Td"]>=6: break
t=r["t"]; tr=r["true"]; ph=r["phase"]; T=r["Td"]; fin=np.where(ph==3)[0][0]+T
cols={0:"#F4D9D4",1:"#F7E7C8",3:"#E2F2EC"}
def curve(ax,zones=False,fs=9):
    i=0
    while i<len(ph)-T:
        j=i
        while j<len(ph)-T and ph[j]==ph[i]: j+=1
        if ph[i]!=2: ax.axvspan(i+T,j+T,color=cols[ph[i]],lw=0,zorder=0)
        i=j
    ax.semilogy(t,tr,color=INK,lw=1.6,label="Drain conductivity (true)")
    ax.semilogy(t,r["meas"],color=PURP,lw=1,ls="--",label="Sensor reading")
    ax.axhline(800,color=RED,lw=1,ls=":"); ax.axhline(10,color=TEAL,lw=1,ls=":")
    ax.text(t[-1],800*1.18,"800 µS/cm  cooling-tower limit",ha="right",color=RED,fontsize=fs)
    ax.text(t[-1],10*1.18,"10 µS/cm  high-quality limit",ha="right",color=TEAL,fontsize=fs)
    ax.set_ylim(0.1,3e4); ax.set_xlim(0,t[-1]); ax.set_ylabel("µS/cm (log)")
    if zones:
        y=1.5e4
        ax.annotate("",xy=(47+T,y),xytext=(T,y),arrowprops=dict(arrowstyle="<->",color=RED,lw=1))
        ax.text((T+47+T)/2,y*1.25,"DIRTY",ha="center",color=RED,fontsize=fs+1,fontweight="bold")
        ax.annotate("",xy=(fin+25,y),xytext=(47+T,y),arrowprops=dict(arrowstyle="<->",color="#B07A10",lw=1))
        ax.text((47+T+fin+25)/2,y*1.25,"TRANSITION",ha="center",color="#B07A10",fontsize=fs+1,fontweight="bold")
        ax.annotate("",xy=(t[-1],y),xytext=(fin+25,y),arrowprops=dict(arrowstyle="<->",color=TEAL,lw=1))
        ax.text((fin+25+t[-1])/2,y*1.25,"RECOVERABLE",ha="center",color=TEAL,fontsize=fs+1,fontweight="bold")
        ax.annotate("pipe delay",xy=(T,1.0),xytext=(T+14,0.3),fontsize=fs,arrowprops=dict(arrowstyle="->",lw=0.8))
        ax.annotate("quick dumps",xy=(95+T,150),xytext=(60,25),fontsize=fs,arrowprops=dict(arrowstyle="->",lw=0.8))
        ax.annotate("spike when overflow restarts",xy=(fin+1,tr[fin+1]),xytext=(fin+20,tr[fin+1]*2.2),fontsize=fs,arrowprops=dict(arrowstyle="->",lw=0.8))
        ax.text(fin+70,3.6,"slow tail to the UPW + CO₂ floor",fontsize=fs)
    ax.legend(loc="center right",bbox_to_anchor=(1.0,0.62),fontsize=fs-0.5,frameon=False)

# slide 5: curve with zones (7.6 x 4.43)
fig,ax=plt.subplots(figsize=(7.6,4.43)); curve(ax,zones=True); ax.set_xlabel("Time in rinse step (s)")
ax.legend(handles=[Patch(color=cols[0],label="Initial overflow"),Patch(color=cols[1],label="Quick dump"),Patch(color=cols[3],label="Final overflow")]+ax.get_legend_handles_labels()[0],
          loc="lower left",bbox_to_anchor=(0.0,-0.32),ncol=5,fontsize=8.5,frameon=False)
fig.savefig(FIG / "s05_rinse_zones.png",dpi=220,bbox_inches="tight"); plt.close(fig)

# slide 11: curve + routing (6.9 x 4.48)
fig=plt.figure(figsize=(6.9,4.48)); gs=fig.add_gridspec(2,1,height_ratios=[2.6,1.25],hspace=0.3)
ax=fig.add_subplot(gs[0]); curve(ax,fs=8); ax.tick_params(labelbottom=False)
ax2=fig.add_subplot(gs[1],sharex=ax); cmap={0:GRAY,1:MINT,2:TEAL}
for k,(name,lab) in enumerate([("Timer","Fixed timer"),("EC only","EC only"),("Proposed","Proposed")]):
    act=s.decide(name,r)
    if name=="Proposed": act=s.tank_check(r,act)
    fl=~np.isnan(tr)
    for i in range(len(t)):
        if fl[i]: ax2.barh(k,1,left=t[i],color=cmap[act[i]],height=0.7,lw=0)
    bad=fl&(act>0)&(tr>=800)
    if bad.any(): ax2.scatter(t[bad],np.full(bad.sum(),k+0.5),marker="v",color=RED,s=12,zorder=5)
    ax2.text(-4,k,lab,ha="right",va="center",fontsize=8.5)
ax2.set_yticks([]); ax2.invert_yaxis(); ax2.set_xlabel("Time in rinse step (s)",fontsize=9); ax2.spines["left"].set_visible(False)
ax2.legend(handles=[Patch(color=GRAY,label="Treatment"),Patch(color=MINT,label="Cooling tower"),Patch(color=TEAL,label="High quality"),
                    plt.Line2D([],[],marker="v",color=RED,ls="",label="Unsafe")],loc="upper center",bbox_to_anchor=(0.45,-0.6),ncol=4,fontsize=8,frameon=False)
fig.savefig(FIG / "s11_rinse_routing.png",dpi=220,bbox_inches="tight"); plt.close(fig)

# slide 12: comparison (8.6 x 3.42)
fig,ax=plt.subplots(figsize=(8.6,3.42))
names=[("Timer","Fixed timer"),("EC only","EC threshold only"),("Proposed (inferred stage)","Proposed, minimum data"),("Proposed","Proposed, full data")]
x=np.arange(len(names)); w=0.34
rec=[R["normal"][n]["recovered_pct"] for n,_ in names]; hq=[R["normal"][n]["hq_pct"] for n,_ in names]
b1=ax.bar(x-w/2,rec,w,color=MINT,label="Total recovered"); b2=ax.bar(x+w/2,hq,w,color=TEAL,label="Of which < 10 µS/cm")
for bars in (b1,b2):
    for b in bars: ax.text(b.get_x()+b.get_width()/2,b.get_height()+1,f"{b.get_height():.0f}%",ha="center",fontsize=9)
lbl=[]
for n,l in names:
    u=R["normal"][n]["runs_with_misroute_pct"]; lbl.append(f"{l}\nunsafe in {u:.1f}% of rinses" if u>0 else f"{l}\nunsafe in 0 rinses")
ax.set_xticks(x); ax.set_xticklabels(lbl,fontsize=9)
for tl,(n,_) in zip(ax.get_xticklabels(),names):
    if R["normal"][n]["runs_with_misroute_pct"]>1: tl.set_color(RED)
ax.set_ylim(0,68); ax.set_ylabel("% of rinse water"); ax.legend(frameon=False,fontsize=9,loc="upper center",ncol=2)
fig.savefig(FIG / "s12_compare.png",dpi=220,bbox_inches="tight"); plt.close(fig)

# slide 14: payback (6.3 x 3.33)
Lr=R["normal"]["Proposed"]["L_per_rinse"]; USD=26000; cap_t=7905*USD/1e6; cen=111323*USD/1e6
def pb(N,cyc,val=31000):
    net=((Lr*cyc*365/1000)*(val-3000)/1e6-20)*N-150
    return (cap_t*N+cen)/net if net>0 else np.nan
N=np.arange(5,121)
fig,ax=plt.subplots(figsize=(6.3,3.33))
for cyc,c in [(144,TEAL),(96,MINT)]:
    ax.plot(N,[pb(n,cyc) for n in N],color=c,lw=2,label=f"{cyc} rinses/day, 31,000 VND/m³")
ax.plot(N,[pb(n,96,50000) for n in N],color=TEAL,ls="--",lw=1.5,label="96 rinses/day, 50,000 VND/m³")
ax.axhline(5,color=INK,lw=0.8,ls=":"); ax.text(120,5.4,"5 years",ha="right",fontsize=8.5)
ax.text(34,23.6,"48 rinses/day: never pays back",fontsize=8.5,color="#7A7068")
ax.set_ylim(0,25); ax.set_xlabel("Number of rinse tanks fitted"); ax.set_ylabel("Payback (years)")
ax.set_title("Payback vs. scale, utilisation and water value",fontsize=10)
ax.legend(frameon=False,fontsize=8,loc="upper right",bbox_to_anchor=(1.0,0.86))
fig.savefig(FIG / "s14_payback.png",dpi=220,bbox_inches="tight"); plt.close(fig)
print("ok")
