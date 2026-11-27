"""Revision 2, R1.4: a biased team assessor and the safeguards of the acceptance review (coefficients known).

The team assesses K and M every 3 BU with a persistent optimistic bias b = +0.05 on both axes (the case of
rev1_assessors.py that ended in premature acceptance in nearly every run), optionally with random error sd 0.05.
Between assessments the decision maker uses the model prediction from the last reading. When the estimated state is
in X_f, a confirmation assessment of cost C_CONF = 1 BU is bought (no new review within 1 BU) from a reviewer whose
reading is   true state + rho*b + e_rev   , e_rev ~ N(0, sd_rev) per review: rho = 1 shares the team bias fully,
rho = 0.5 half of it, rho = 0 not at all. Variants of the review:
  'same team'      the confirming reading is the team's own (rho = 1, team noise)
  'outside'        accept if the reviewer reads at least the target on both axes
  'outside+margin' accept if it reads at least the target plus 0.05 (one rubric level if the anchors were equally spaced)
  'record audit'   a record-based review, represented here by an assessment of the true state with random error
                   (sd 0.01-0.03) and a residual bias of 0-0.02 in the team's direction (rho = 0-0.4), margin 0-0.04;
                   the reconstruction of K and M from uncertainty records and test matrices is not simulated
  'reconcile'      as 'outside', and when the review fails, the lower of the team's and the reviewer's readings on each
                   axis replaces the estimate and the team's later readings are corrected by the observed difference
                   (the mean, over failed reviews, of the reviewer's minus the team's uncorrected reading on that axis, at the
                   same review, applied only when negative; the team also reads the state at each review)
Premature: true state outside X_f at acceptance. Excess: relative to the same policy observing the true state (plus
one review). Headroom procedure (Table 6); 600 runs per condition on the random numbers of rev1_assessors.py."""
import json, numpy as np
from multiprocessing import Pool
from kmc_model import P, TARGET, X0, rates, in_target, policy_procedure, simulate

C_CONF, DT, CMAX, N = 1.0, 3.0, 80.0, 600
B = np.array([0.05, 0.05])
pol = lambda K, M: policy_procedure(K, M, {})

def run(args):
    sd_team, review, rho, sd_rev, margin, rep = args
    rng = np.random.default_rng(5000 + rep); arng = np.random.default_rng(9000 + rep); rrng = np.random.default_rng(13000 + rep)
    corr = np.zeros(2); diffs = [[], []]
    def team(K, M):
        return np.clip(np.array([K, M]) + B + arng.normal(0, sd_team, 2) * (sd_team > 0) + corr, 0, 1)
    def reviewer(K, M):
        if review == "same team": return team(K, M)
        # outside reviewer or record audit
        return np.clip(np.array([K, M]) + rho * B + rrng.normal(0, sd_rev, 2) * (sd_rev > 0), 0, 1)
    K, M = X0; Kh, Mh = team(K, M); c = 0.0; nxt = DT; last_rev = -9; accepted = False; prem = False; nrev = 0
    while not accepted and c < CMAX:
        if in_target(Kh, Mh) and c - last_rev >= 1.0 - 1e-9:
            c += C_CONF; last_rev = c; nrev += 1; o = reviewer(K, M)
            if o[0] >= TARGET[0] + margin and o[1] >= TARGET[1] + margin:
                accepted = True; prem = not in_target(K, M); break
            if review == "reconcile":
                t = team(K, M)            # the team reads the same state at the review
                for j in range(2): diffs[j].append(o[j] - (t[j] - corr[j]))
                corr[:] = [min(0.0, float(np.mean(diffs[j]))) for j in range(2)]
                Kh, Mh = np.minimum(o, t)
            else:
                Kh, Mh = o
            continue
        a = pol(Kh, Mh)
        fk, fm, h = rates(K, M, a, P)
        if rng.random() < min(h * 0.1, 1):
            K = max(K - P["dK"], 0); M = max(M - P["dM"], 0); c += P["rework"]; Kh = max(Kh - P["dK"], 0); Mh = max(Mh - P["dM"], 0)
        else:
            K = min(K + fk * 0.1, 1); M = min(M + fm * 0.1, 1)
            fkh, fmh, _ = rates(Kh, Mh, a, P); Kh = min(Kh + fkh * 0.1, 1); Mh = min(Mh + fmh * 0.1, 1)
        c += 0.1
        if c >= nxt - 1e-9: Kh, Mh = team(K, M); nxt = c + DT
    d = (max(TARGET[0] - K, 0), max(TARGET[1] - M, 0))
    return dict(cost=c, premature=prem, accepted=accepted, reviews=nrev, deficit=max(d) if prem else 0.0)

def ref(rep): return simulate(lambda K, M, h: pol(K, M), rng=np.random.default_rng(5000 + rep))[0] + C_CONF

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]

CONDS = []
for sd_team in (0.0, 0.05):
    CONDS.append((sd_team, "same team", 1.0, 0.0, 0.0))
    for rho in (1.0, 0.5, 0.0):
        for review, margin in (("outside", 0.0), ("outside+margin", 0.05), ("reconcile", 0.0)):
            CONDS.append((sd_team, review, rho, 0.05, margin))
    # record audit: K and M recomputed from the evidence record by their quantitative definitions (S1 Sec. 1:
    # K = 1 - U/U0 from the validated uncertainty, M = share of envelope points passed), small error, no team bias
    for margin in (0.0, 0.02):
        CONDS.append((sd_team, "record audit", 0.0, 0.01, margin))
    # second revision, sensitivity of the record audit: error sd 0.01-0.03, residual bias 0-0.02 in the direction of the
    # team's bias (rho = residual / 0.05), margin 0.02 or 0.04
    for sd_a in (0.01, 0.02, 0.03):
        for res in (0.0, 0.01, 0.02):
            for margin in (0.02, 0.04):
                c = (sd_team, "record audit", round(res / 0.05, 3), sd_a, margin)
                if c not in CONDS: CONDS.append(c)

if __name__ == "__main__":
    out = {"runs": N, "bias": B.tolist(), "C_CONF": C_CONF, "results": []}
    with Pool(2) as pool:
        R = np.array(pool.map(ref, range(N), chunksize=50)); out["ref_mean"] = float(R.mean())
        for cnd in CONDS:
            rr = pool.map(run, [cnd + (r,) for r in range(N)], chunksize=25)
            c = np.array([x["cost"] for x in rr]); k = sum(x["premature"] for x in rr)
            dfc = [x["deficit"] for x in rr if x["premature"]]
            res = dict(sd_team=cnd[0], review=cnd[1], rho=cnd[2], sd_rev=cnd[3], margin=cnd[4], mean=float(c.mean()),
                       excess=float(100 * (c.mean() / R.mean() - 1)), premature=k / N, premature_ci95=wilson(k, N),
                       deficit_mean=float(np.mean(dfc)) if dfc else 0.0, reviews=float(np.mean([x["reviews"] for x in rr])),
                       not_accepted=int(sum(not x["accepted"] for x in rr)))
            out["results"].append(res); print(res, flush=True)
    json.dump(out, open("rev1/bias_safeguards.json", "w"), indent=1)
