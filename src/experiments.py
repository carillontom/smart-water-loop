"""Extra experiments used in report Section 3.5 and 4.2. Run after sim.py.

  margins : shorter stable time / restart block, rules only vs AI + rules (500 rinses, 10% sensor faults)
  gate    : stage inference without tool data: elapsed-time, flow-pattern or no gate
  recipe  : drained / recovered litres per batch for SC1, HF, SC2 (used by the opportunity score)

Run:  python src/experiments.py            (all three, a few minutes)
      python src/experiments.py margins    (one of them)
"""
import json, sys
import numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; RES = ROOT / "results"; RES.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "src"))
import sim as S

def _reset():
    S.STABLE, S.BLOCK, S.GATE = 10, 15, "time"

def margins():
    S.STRATS = ["Rules (no AI)", "Proposed"]; res = {}
    for st, bl in [(10,15),(5,15),(3,15),(10,8),(5,8),(3,8),(1,5),(0,3),(5,4),(3,4)]:
        S.STABLE, S.BLOCK = st, bl; S.rng = np.random.default_rng(11)
        out, _ = S.run_eval(500, 0.10)
        res[f"{st}/{bl}"] = {k: dict(recovered_pct=round(v['recovered_pct'],1), hq_pct=round(v['hq_pct'],1),
                             runs_unsafe_pct=round(v['runs_with_misroute_pct'],2), delay_tower_s=v['delay_median_s'],
                             delay_hq_s=v['delayP_median_s']) for k, v in out.items()}
        print("stable/block", st, bl, res[f"{st}/{bl}"], flush=True)
    json.dump(res, open(RES / "sweep_margins.json", "w"), indent=1); _reset()

def gate():
    S.STRATS = ["Rules (inferred stage)", "Proposed (inferred stage)"]; res = {}
    for g in ["time", "flow", "none"]:
        S.GATE = g; S.rng = np.random.default_rng(11)
        out, _ = S.run_eval(500, 0.10)
        res[g] = {k: dict(recovered_pct=round(v['recovered_pct'],1), hq_pct=round(v['hq_pct'],1),
                  runs_unsafe_pct=round(v['runs_with_misroute_pct'],1)) for k, v in out.items()}
        print("gate", g, res[g], flush=True)
    json.dump(res, open(RES / "sweep_gate.json", "w"), indent=1); _reset()

def recipe():
    S.rng = np.random.default_rng(5); out = {}
    for rc in ["SC1", "HF", "SC2"]:
        for strat in ["Rules (no AI)", "Rules (inferred stage)"]:
            D, Rr, H = [], [], []
            for _ in range(200):
                r = S.make_run(rc); act = S.tank_check(r, S.decide(strat, r)); fl = ~np.isnan(r["true"]); act = np.where(fl, act, 0)
                L = r["flow"] / 60; D.append(L[fl].sum()); Rr.append(L[act > 0].sum()); H.append(L[act == 2].sum())
            out[f"{rc}|{strat}"] = dict(drain=float(np.mean(D)), rec=float(np.mean(Rr)), hq=float(np.mean(H)))
            print(rc, strat, out[f"{rc}|{strat}"], flush=True)
    json.dump(out, open(RES / "per_recipe.json", "w"), indent=1)

if __name__ == "__main__":
    todo = sys.argv[1:] or ["margins", "gate", "recipe"]
    for name in todo: {"margins": margins, "gate": gate, "recipe": recipe}[name]()
