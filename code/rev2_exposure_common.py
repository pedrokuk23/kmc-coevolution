"""Revision 2, R1.5: the exposure-limit comparison of S1 Sec. 4.6 on a common benchmark.

The headroom procedure without waiting (the test proceeds once no knowledge deficit remains, step 3b resolved by
re-approving the limit) and with waiting (step 3b resolved by building knowledge until K >= K_test) are both
compared with the same two references: the unconstrained optimum of (12) and the optimum with the hard limit
h_max = 0.05 BU^-1 (rev1_constrained.solve_dp_limit). All four policies run on the same random numbers.
Envelope: the 300 parameter sets of Sec. V-D. Their runs already exist on common random numbers (seed of each set,
150 runs): unconstrained optimum and headroom from envelope.json, limited optimum and headroom with waiting from
rev1/constrained.json, so they are combined here rather than re-run.
Launch-data hazard (lambda_T = 0.90 BU^-1): 1000 runs on seed 7; the four means are cached in
rev1/exposure_common_launch.json (delete it to rerun them).
"""
import json, numpy as np
from multiprocessing import Pool
from kmc_model import *
from rev1_constrained import solve_dp_limit

def run(p, x0, seed, n):
    g, V, pol, Q = solve_dp(p=p); dpu = make_dp_policy(g, pol, Q)
    g, V, pol, Q = solve_dp_limit(p=p); dpl = make_dp_policy(g, pol, Q)
    pols = dict(dp_unc=dpu, dp_lim=dpl,
                headroom=lambda K, M, h: policy_procedure(K, M, h, p=p, wait_haz=False),
                headroom_wait=lambda K, M, h: policy_procedure(K, M, h, p=p, wait_haz=True))
    out = {}
    for k, f in pols.items():
        rng = np.random.default_rng(seed); a = np.array([simulate(f, p=p, x0=x0, rng=rng) for _ in range(n)])
        out[k] = float(a[:, 0].mean())
    out["binding"] = bool(K_haz(p) > K_need(p))
    return out

def job(e): return dict(seed=e["seed"], **run(e["params"], tuple(e["x0"]), e["seed"], 150))

def summ(rows):
    s = {}
    for ref in ("dp_unc", "dp_lim"):
        for k in ("headroom", "headroom_wait"):
            x = np.array([100 * (r[k] / r[ref] - 1) for r in rows])
            s[f"{k}_vs_{ref}"] = dict(median=float(np.median(x)), p90=float(np.percentile(x, 90)), max=float(x.max()))
    return s

if __name__ == "__main__":
    p = dict(P); p.update(lamT=0.90)
    lh = json.load(open("rev1/exposure_common_launch.json")) if __import__("os").path.exists("rev1/exposure_common_launch.json") else run(p, X0, 7, 1000)
    lh["excess"] = {f"{k}_vs_{ref}": 100 * (lh[k] / lh[ref] - 1) for ref in ("dp_unc", "dp_lim") for k in ("headroom", "headroom_wait")}
    print(json.dumps(lh, indent=1), flush=True)
    E = {e["seed"]: e for e in json.load(open("envelope.json"))}; C = json.load(open("rev1/constrained.json"))["sets"]
    res = [dict(seed=c["seed"], binding=c["binding"], dp_unc=E[c["seed"]]["dp"], dp_lim=c["dp_lim"], headroom=E[c["seed"]]["headroom"],
                headroom_wait=c["hr_hard"]) for c in C]
    assert all(abs(c["dp_unc"] - E[c["seed"]]["dp"]) < 1e-9 for c in C)
    out = dict(hmax=0.05, launch_hazard=lh, envelope=dict(n=len(res), binding=int(sum(r["binding"] for r in res)), all=summ(res),
               binding_only=summ([r for r in res if r["binding"]])), sets=res)
    json.dump(out, open("rev1/exposure_common.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "sets"}, indent=1))
