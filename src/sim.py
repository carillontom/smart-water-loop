"""
SMART-WATER LOOP - digital twin of a batch quick-dump rinse and the diversion logic.

Rinse model: transport delay + fast exponential decay + slow tail, on a quick-dump (QDR)
sequence (initial overflow -> quick dumps -> refill -> final overflow), restart spikes,
CO2 floor. Decision logic: fixed timer, EC threshold only, engineering rules (no AI),
and the proposed AI forecast + engineering rules, each with full or minimal tool data.

All inputs are ASSUMPTIONS anchored on public sources (see README). This is synthetic
data, not production data.

Run:  python src/sim.py      -> results/results.json   (about 1-2 minutes)
"""
import numpy as np, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
from sklearn.ensemble import HistGradientBoostingClassifier
rng = np.random.default_rng(7)

DT = 1.0
V = 22.5             # tank volume (L) = 45 s refill x 30 L/min (MicroTech QDR guide)
PWR, WWR = 10.0, 800.0        # destination limits (uS/cm): high quality / cooling-tower make-up (PUB 2022)
SENSOR_TAU = 2.0     # EC sensor lag (s); CLS21E t95 <= 2 s
VALVE_DELAY = 3      # diverter valve delay (s) - assumption
HORIZON = 10         # forecast horizon (s)
STABLE = 10          # minimum stable time below the limit, while flowing, before recovery (s)
BLOCK = 15           # block recovery for this long after flow restarts (restart spike) (s)
GATE = 'time'        # stage inference without tool data: 'time' (elapsed time), 'flow' (flow pattern) or 'none'
HYST = 0.8           # enter recovery below 0.8 x limit, leave above 1.0 x limit

# recipe: C0 range (uS/cm), number of quick dumps, final overflow (s), solvent?
RECIPES = {
    "SC1":  ((300, 3000), 2, 180, False),
    "HF":   ((1000, 8000), 3, 180, False),
    "SC2":  ((2000, 20000), 2, 200, False),
    "SOLV": ((5, 50), 0, 240, True),     # post-IPA: low EC but organics
}
NAMES = list(RECIPES)
PH_INIT, PH_DUMP, PH_REFILL, PH_FINAL = 0, 1, 2, 3

def make_run(recipe, fault=None, scale=1.0):
    (ca, cb), ndump, tfin, solv = RECIPES[recipe]
    C0 = rng.uniform(ca, cb) * scale
    base = rng.uniform(0.1, 1.0)                    # late rinse floor: UPW 0.055, ~1 with CO2 (Thermo Fisher)
    a = rng.uniform(0.002, 0.01); tau2 = rng.uniform(60, 180)   # slow release from features / surfaces
    f_res = rng.uniform(0.03, 0.08)                 # film left after each dump
    Td = int(rng.integers(3, 13))                   # pipe transport delay to the sensor (s)
    q_hi = rng.uniform(26, 34); q_lo = rng.uniform(5, 10)       # L/min (MicroTech)
    tfin = int(tfin * rng.uniform(0.85, 1.15))
    seq = [(PH_INIT, 30, q_hi)]
    for _ in range(ndump): seq += [(PH_DUMP, 5, V/5*60), (PH_REFILL, 45, 0.0)]
    seq += [(PH_FINAL, tfin, q_lo if not solv else 15.0)]
    phase, flow = [], []
    for ph, d, q in seq: phase += [ph]*d; flow += [q]*d
    n = len(phase); phase = np.array(phase); flow = np.array(flow)
    tank = np.empty(n); C = C0; M_tail = a*C0*V
    for i in range(n):
        t = i*DT; rel = M_tail/tau2*np.exp(-t/tau2)          # slow tail source
        ph = phase[i]
        if ph in (PH_INIT, PH_FINAL):
            qs = flow[i]/60
            C += DT*(qs/V*(base - C) + rel/V)
        elif ph == PH_DUMP:
            pass                                             # tank drains at C
        else:
            if phase[i-1] == PH_DUMP: C = base + f_res*(C-base)   # refill dilutes the film
            C += DT*rel/V
        tank[i] = C
    # drain water at the sensor: tank water delayed by Td; no flow during refill
    # water and flow at the sensor/valve arrive Td seconds after leaving the tank
    n += Td; tank = np.concatenate([tank, np.full(Td, tank[-1])])
    phase = np.concatenate([phase, np.full(Td, PH_FINAL)]); flow_t = np.concatenate([flow, np.zeros(Td)])
    flow = np.concatenate([np.zeros(Td), flow_t[:n-Td]])
    true = np.full(n, np.nan)
    for i in range(n):
        if flow[i] > 0: true[i] = tank[i-Td]
    # spike when overflow restarts after a refill: resuspended film + dead leg
    for i in range(1, n-Td):
        if phase[i] == PH_FINAL and phase[i-1] == PH_REFILL:
            true[i+Td:i+Td+3] = np.maximum(true[i+Td:i+Td+3], 3*tank[i] + 0.02*C0)
    # sensor: holds last value when no flow, first-order lag, 2% noise
    meas = np.empty(n); m = base               # drain line starts with stagnant clean water
    for i in range(n):
        x = true[i] if not np.isnan(true[i]) else m
        m += (x-m)*DT/SENSOR_TAU; meas[i] = m
    meas *= (1 + rng.normal(0, 0.02, n))
    if fault == "drift_low": meas *= 0.3
    if fault == "stuck_low": meas[:] = 5.0
    state = phase.copy(); state_ok = np.ones(n, bool)
    if fault == "stale_state": state[:] = PH_FINAL                 # tool state frozen showing 'final rinse'
    if fault == "comms_loss": state_ok[:] = False
    tank_meas = tank*(1 + rng.normal(0, 0.02, n))          # tool's in-tank resistivity/EC cell (via EAP status variable)
    if fault == "stale_state": tank_meas[:] = tank_meas[0]*0 + 1.0     # frozen tool data reads 'clean'
    dump_no = np.zeros(n, int); k = 0
    for i in range(n):
        if phase[i] == PH_DUMP and (i == 0 or phase[i-1] != PH_DUMP): k += 1
        dump_no[i] = k if phase[i] == PH_DUMP else 0
    return dict(recipe=recipe, t=np.arange(n)*DT, true=true, meas=meas, flow=flow, phase=phase,
                tank_meas=tank_meas, Td=Td, dump_no=dump_no,
                state=state, state_ok=state_ok, solv=solv, C0=C0, fault=fault)

def feat_matrix(r, use_state=True):
    m = np.log(np.maximum(r["meas"], 1e-3)); n = len(m); idx = np.arange(n); j = np.maximum(0, idx-5)
    slope = (m-m[j])/np.maximum(idx-j, 1)
    oh = np.tile([1.0 if r["recipe"] == k else 0.0 for k in NAMES], (n, 1))
    # time since the current phase started (from tool state) or elapsed time only
    st = r["state"]; tsp = np.zeros(n)
    for i in range(1, n): tsp[i] = tsp[i-1]+1 if st[i] == st[i-1] else 0
    cols = [oh, r["t"], m, slope, r["flow"]]
    if use_state: cols += [st == PH_FINAL, tsp]
    return np.column_stack(cols).astype(float)

def labels(r, thr):
    tr = np.where(np.isnan(r["true"]), 0, r["true"]); n = len(tr); y = np.zeros(n)
    for i in range(n):
        end = min(n, i+VALVE_DELAY+HORIZON); y[i] = float(np.all(tr[i:end] < thr))
    return y

# ---------- training on synthetic rinses (SC1, HF, SC2) ----------
def train(use_state):
    X, yP, yW = [], [], []
    for _ in range(1500):
        r = make_run(rng.choice(NAMES[:3])); F = feat_matrix(r, use_state)
        X.append(F[::2]); yP.append(labels(r, PWR)[::2]); yW.append(labels(r, WWR)[::2])
    X = np.vstack(X)
    return (HistGradientBoostingClassifier(max_iter=200).fit(X, np.concatenate(yP)),
            HistGradientBoostingClassifier(max_iter=200).fit(X, np.concatenate(yW)))
MODEL_S = train(True); MODEL_I = train(False)

# fixed timer designed on worst case: 99th percentile safe point + 20 s
def safe_point(r, thr):
    tr = np.where(np.isnan(r["true"]), 0, r["true"]); bad = np.where(tr >= thr)[0]
    return (bad[-1]+1) if len(bad) else 0
TIMER = {}
for k in NAMES[:3]:
    runs = [make_run(k) for _ in range(300)]
    TIMER[k] = (np.percentile([safe_point(r, WWR) for r in runs], 99)+20,
                np.percentile([safe_point(r, PWR) for r in runs], 99)+20)

def sensor_healthy(r, i):
    if r["solv"]: return True
    T = r["Td"]
    if T+5 <= i <= T+25 and r["meas"][i] < 0.1*RECIPES[r["recipe"]][0][0]: return False   # too low when first water arrives
    if r["meas"][i] < 0.03: return False                                            # below physical floor
    return True

def decide(strategy, r):
    n = len(r["t"]); out = np.zeros(n, int)
    if strategy == "Timer":
        if not r["solv"]:
            tw, tp = TIMER[r["recipe"]]
            out[r["t"] >= tw] = 1; out[r["t"] >= tp] = 2
    elif strategy == "EC only":
        m = r["meas"]; out[m < HYST*WWR] = 1; out[m < HYST*PWR] = 2
    else:
        use_state = strategy in ("Proposed", "Rules (no AI)")
        rules_only = strategy.startswith("Rules")
        dump_start = {}
        mP, mW = MODEL_S if use_state else MODEL_I
        F = feat_matrix(r, use_state)
        if rules_only: pP = np.ones(n); pW = np.ones(n)        # no forecast: engineering rules only
        else: pP = mP.predict_proba(F)[:, 1]; pW = mW.predict_proba(F)[:, 1]
        faulted = False; cur = 0; okW = okP = 0
        nominal_final = 30 + 50*RECIPES[r["recipe"]][1]
        for i in range(n):
            m = r["meas"][i]
            # Shield 3 hard rules: solvent rinses, missing state, not in final rinse
            if r["solv"] or not r["state_ok"][i]: out[i] = 0; continue
            # first-rinse peak (initial overflow) always to treatment
            if use_state: eligible = r["state"][i] != PH_INIT
            else:          # inferred stage: no rinse-step flag -> elapsed time past initial overflow + margin
                if GATE == "time": eligible = r["t"][i] > 30 + 12 + 20
                elif GATE == "flow": eligible = bool(np.any(r["flow"][:i+1] == 0) and np.any(r["flow"][:i+1] > 0))
                else: eligible = True
            if not sensor_healthy(r, i): faulted = True
            # hysteresis + minimum stable time, counted only while water flows
            fl = r["flow"][i] > 0
            okW = (okW+1 if fl else okW) if m < HYST*WWR else (okW if m < WWR else 0)
            okP = (okP+1 if fl else okP) if m < HYST*PWR else (okP if m < PWR else 0)
            # block recovery for 15 s after flow restarts (spike + transport delay)
            if np.any(r["flow"][max(0, i-BLOCK):i+1] == 0): okW = okP = 0; eligible = False
            # full data: qualify quick-dump water with the tool's in-tank reading taken before the dump
            j = i + VALVE_DELAY - r["Td"]          # tool time of the water that will reach the valve when it moves
            if use_state and 0 <= j < n and r["state"][j] == PH_DUMP and r["dump_no"][j] >= 2 and not faulted:
                ds = j - int(np.sum(r["state"][max(0, j-5):j] == PH_DUMP))          # dump start index
                c_pre = r["tank_meas"][max(ds-1, 0)]
                cur = 2 if c_pre < HYST*PWR else (1 if c_pre < HYST*WWR else 0)
                out[i] = cur; continue
            if faulted or not eligible: cur = 0
            else:
                if pP[i] > 0.95 and okP >= STABLE: cur = 2
                elif pW[i] > 0.95 and okW >= STABLE: cur = 1
                else: cur = 0
            out[i] = cur
    act = np.zeros(n, int); act[VALVE_DELAY:] = out[:-VALVE_DELAY]
    return act

def tank_check(r, act):
    sel = (act > 0) & ~np.isnan(r["true"])
    if sel.sum() == 0: return act
    w = r["flow"][sel]; true_avg = np.sum(r["true"][sel]*w)/w.sum(); pred_avg = np.sum(r["meas"][sel]*w)/w.sum()
    # tank analyzer (true batch quality) vs what the drain sensors predicted; >30% worse -> batch to treatment
    if r["solv"] or true_avg/max(pred_avg, 1e-3) > 1.3 or true_avg >= WWR: return np.zeros_like(act)
    hq = (act == 2) & ~np.isnan(r["true"])
    if hq.any():
        w = r["flow"][hq]; hq_true = np.sum(r["true"][hq]*w)/w.sum(); hq_pred = np.sum(r["meas"][hq]*w)/w.sum()
        if hq_true >= PWR or hq_true/max(hq_pred, 1e-3) > 1.3: act = np.where(act == 2, 1, act)   # reclassify batch
    return act

STRATS = ["Timer", "EC only", "Rules (no AI)", "Proposed", "Rules (inferred stage)", "Proposed (inferred stage)"]  # Proposed = full data (rinse-step flag + tool tank EC)
def run_eval(n_runs, fault_rate=0.0, fault=None, scale=1.0):
    acc = {s: dict(tot=0, rec=0, hq=0, bad=0, down=0, clean=0, missed=0, runs_bad=0, delays=[], delaysP=[]) for s in STRATS}
    per_rinse = {s: [] for s in STRATS}; safe_pts = {k: [] for k in NAMES[:3]}
    for _ in range(n_runs):
        rc = rng.choice(NAMES, p=[0.3, 0.3, 0.3, 0.1])
        f = fault if (fault and rng.random() < fault_rate) else None
        if fault is None and fault_rate > 0 and rng.random() < fault_rate: f = rng.choice(["drift_low", "stuck_low"])
        r = make_run(rc, f, scale if f is None and scale != 1.0 else (5.0 if f == "excess_chem" else 1.0))
        L = r["flow"]/60*DT; tr = r["true"]; flowing = ~np.isnan(tr)
        clean = flowing & (tr < WWR) & (not r["solv"]) & (r["t"] >= safe_point(r, WWR))
        if not r["solv"]: safe_pts[rc].append((safe_point(r, WWR), safe_point(r, PWR), len(tr)))
        for s in STRATS:
            act = decide(s, r)
            if s.startswith("Proposed") or s.startswith("Rules"): act = tank_check(r, act)
            act = np.where(flowing, act, 0); a = acc[s]
            rec = act > 0; bad = rec & ((r["solv"]) | (tr >= WWR)); down = (act == 2) & (tr >= PWR) & ~bad
            a["tot"] += L[flowing].sum(); a["rec"] += L[rec].sum(); a["hq"] += L[act == 2].sum()
            a["bad"] += L[bad].sum(); a["down"] += L[down].sum(); a["clean"] += L[clean].sum(); a["missed"] += L[clean & ~rec].sum()
            a["runs_bad"] += int(bad.any()); per_rinse[s].append(L[rec].sum())
            if clean.any() and rec.any() and not r["solv"]:
                a["delays"].append(int(np.argmax(rec)) - safe_point(r, WWR))
            if (act == 2).any() and not r["solv"]:
                a["delaysP"].append(int(np.argmax(act == 2)) - safe_point(r, PWR))
    out = {}
    for s, a in acc.items():
        d = np.array(a["delays"]) if a["delays"] else np.array([np.nan])
        dP = np.array(a["delaysP"]) if a["delaysP"] else np.array([np.nan])
        out[s] = dict(recovered_pct=100*a["rec"]/a["tot"], hq_pct=100*a["hq"]/a["tot"],
                      misrouted_pct=100*a["bad"]/a["tot"], downgrade_pct=100*a["down"]/a["tot"], runs_with_misroute_pct=100*a["runs_bad"]/n_runs,
                      missed_clean_pct=100*a["missed"]/max(a["clean"], 1e-9),
                      delay_median_s=float(np.nanmedian(d)), delay_p90_s=float(np.nanpercentile(d, 90)),
                      delayP_median_s=float(np.nanmedian(dP)), delayP_p90_s=float(np.nanpercentile(dP, 90)),
                      L_per_rinse=float(np.mean(per_rinse[s])), drain_L_per_rinse=a["tot"]/n_runs)
    sp = {}
    for k, v in safe_pts.items():
        if not v: continue
        v = np.array(v)
        sp[k] = dict(W_median=float(np.median(v[:,0])), P_median=float(np.median(v[:,1])), P_p5=float(np.percentile(v[:,1],5)),
                     P_p95=float(np.percentile(v[:,1],95)), rinse_len_median=float(np.median(v[:,2])))
    return out, sp

if __name__ == "__main__":
    res = {}
    res["normal"], res["safe_points"] = run_eval(800)
    res["faults_10pct"], _ = run_eval(800, 0.10)
    for f in ["drift_low", "stuck_low", "stale_state", "comms_loss", "excess_chem"]:
        res[f], _ = run_eval(200, 1.0, f)
    res["timer_s"] = {k: dict(cooling_tower=float(v[0]), high_quality=float(v[1])) for k, v in TIMER.items()}
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(res, open(ROOT / "results" / "results.json", "w"), indent=1)
    for k in ["normal", "faults_10pct", "drift_low", "stuck_low", "stale_state", "comms_loss", "excess_chem"]:
        print("==", k)
        for s, v in res[k].items(): print(f"  {s:28s} rec {v['recovered_pct']:5.1f}  hq {v['hq_pct']:5.1f}  bad {v['misrouted_pct']:6.3f} dn {v['downgrade_pct']:5.2f}  runsbad {v['runs_with_misroute_pct']:5.1f}  missed {v['missed_clean_pct']:5.1f}  dW {v['delay_median_s']:4.0f}/{v['delay_p90_s']:4.0f} dP {v['delayP_median_s']:4.0f}/{v['delayP_p90_s']:4.0f}  L/rinse {v['L_per_rinse']:5.1f}/{v['drain_L_per_rinse']:5.1f}")
    print(res["safe_points"]); print(res["timer_s"])
