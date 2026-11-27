"""Revision 2, R1.3: an observable applicability check for the proxy of (10), and what to do when it fails.

Setting of Sec. V-H and rev1_valdata_env.py (three-state model, rates known): the 12 envelope sets with rho_T = r_T and
rho_E = 0.05 or 0.40, and the base-set variants. The team records, at every assessment (every 3 BU), the validation-
domain coverage D together with M (both with assessment error sd 0.03). The proxy Kbar(M) assumes that coverage
tracks demonstrated maturity; the check flags it as unsupported when an assessment shows D - M > tau.
Policies (same random numbers as rev1_valdata_env.py, seeds 20000 + i, 300 runs; excess over the stored optimum of
the extended model, opt3):
  head_D     Table 6 with the true rates (greedy knowledge step)
  opt3       optimal policy of the extended model (41^3 grid), the plan to use once D is modeled explicitly
  switch     head_D until the check first flags, then opt3 for the rest of the project
Rates of D are known here; in practice they must be fitted from the recorded coverage, which was not simulated.
The look-ahead step of rev1_valdata_rule2.py is not used: it lost up to 8.6 points where coverage tracked maturity.
"""
import json, sys, numpy as np
from multiprocessing import Pool
import rev1_valdata as v, rev1_valdata_rule2 as vr2, envelope as env
from kmc_model import P, TARGET, X0, K_need, hazard

TAUS = (0.05, 0.10, 0.15, 0.20); NR = 300; SD = 0.03; DT = 3.0

def make_head_D(p):
    Kn = K_need(p)
    def know(K, M, D):
        return max(("S", "E", "T"), key=lambda a: float(v.rates3(K, M, D, a, p)[0]) - float(v.rates3(K, M, D, a, p)[3]) * p["dK"])
    def f(K, M, D, haz_max=0.05):
        gK, gM = max(TARGET[0] - K, 0), max(TARGET[1] - M, 0)
        if gM > 0 and K >= Kn - 1e-9 and float(hazard(K, p["lamT"], p)) <= haz_max: return "T"
        if gK > 0 or K < Kn: return know(K, M, D)
        return "T"
    return f

_OPT = {}
def sim(p, kind, tau, i, dc=0.1, cmax=200, name=None):
    rng = np.random.default_rng(20_000 + i); arng = np.random.default_rng(40_000 + i)
    hD = make_head_D(p); hDD = _OPT[name] if name in _OPT else None
    K, M = X0; D = v.D0; c = 0.0; nxt = 0.0; flagged = False; c_flag = None
    while not v.in_tgt(K, M, 0.005) and c < cmax:
        if kind == "switch" and not flagged and c >= nxt - 1e-9:
            if (D + arng.normal(0, SD)) - (M + arng.normal(0, SD)) > tau: flagged = True; c_flag = c
            nxt = c + DT
        pol = hD if kind == "head_D" else hDD if kind == "opt3" else (hDD if flagged else hD)
        a = pol(K, M, D); fk, fm, fd, h = v.rates3(K, M, D, a, p)
        if rng.random() < min(float(h) * dc, 1):
            K = max(K - p["dK"], 0); M = max(M - p["dM"], 0); c += p["rework"]
        else:
            K = min(K + float(fk) * dc, 1); M = min(M + float(fm) * dc, 1); D = min(D + float(fd) * dc, 1)
        c += dc
    return c, flagged, c_flag

def job(a):
    name, p, kind, tau, i = a
    if name not in _OPT:
        g3, V3, Q3, it = v.solve3(p, n=41); _OPT.clear(); _OPT[name] = v.pol_opt3(g3, Q3)
    return name, kind, tau, sim(p, kind, tau, i, name=name)

if __name__ == "__main__":
    VE = json.load(open("rev1/valdata_env.json"))
    cases = []
    for nm, upd in [("base, rhoE=0.40", dict(rhoE=0.40, rhoT=0.22)), ("base, rhoE=0.05", dict(rhoE=0.05, rhoT=0.22)),
                    ("base, rhoE=0.05, rhoT=0.50", dict(rhoE=0.05, rhoT=0.50))]:
        q = dict(P); q.update(upd)
        key = [k for k in VE["base_variants"] if k.startswith(nm) and (nm.endswith("0.50") or "rhoT" not in k)][0]
        cases.append((nm, q, VE["base_variants"][key]["opt3_mean"], VE["base_variants"][key]))
    for r in VE["envelope"]:
        p, x0 = env.draw(r["seed"])
        for rhoE in ("0.05", "0.4"):
            q = dict(p); q.update(rhoE=float(rhoE), rhoT=p["rT"]); cases.append((f"set {r['seed']}, rhoE={rhoE}", q, r[rhoE]["opt3_mean"], r[rhoE]))
    res = []
    with Pool(2) as pool:
        for nm, q, _, _ in cases:      # one case at a time: each worker solves the extended program once per case
            jobs = [(nm, q, kind, tau, i) for kind, tau in [("head_D", None), ("opt3", None)] + [("switch", t) for t in TAUS] for i in range(NR)]
            res += pool.map(job, jobs, chunksize=len(jobs) // 2 + 1); print(nm, flush=True)
    agg = {}
    for nm, kind, tau, (c, fl, cf) in res: agg.setdefault((nm, kind, tau), []).append((c, fl))
    out = {"runs": NR, "sd": SD, "taus": TAUS, "cases": []}
    for nm, q, ref, stored in cases:
        rec = {"case": nm, "opt3_mean_stored": ref, "stored": {k: stored.get(k) for k in ("head_D", "head_DD2", "opt2")}}
        for kind, tau in [("head_D", None), ("opt3", None)] + [("switch", t) for t in TAUS]:
            x = agg[(nm, kind, tau)]; key = kind if tau is None else f"switch_{tau:.2f}"
            rec[key] = float(100 * (np.mean([c for c, _ in x]) / ref - 1)); rec[key + "_mean"] = float(np.mean([c for c, _ in x]))
            if tau is not None: rec[key + "_flag_share"] = float(np.mean([f for _, f in x]))
        out["cases"].append(rec); print(json.dumps(rec), flush=True)
    for key in ["head_D", "opt3"] + [f"switch_{t:.2f}" for t in TAUS]:
        x = np.array([c[key] for c in out["cases"]])
        out[f"summary_{key}"] = dict(median=float(np.median(x)), max=float(x.max()), within5=int((x <= 5).sum()), n=len(x))
    json.dump(out, open("rev1/proxy_check.json", "w"), indent=1)
    print({k: v for k, v in out.items() if k.startswith("summary")})
