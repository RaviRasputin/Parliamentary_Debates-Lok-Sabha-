"""WP1: rerun the validated 1962-99 gap series with the MEA voice restricted by speaker and audience.

Same data, rules and bootstrap as validated_series.py (weapons-and-security scope, codebook 1.1);
only the set of MEA passages changes. The variant 'all' must reproduce validation/series_gap.csv.
Usage: python3 -I mea_filter_series.py VALDIR
Reads VALDIR/mea_passage_items.csv (from mea_items.py). Writes VALDIR/series_gap_mea_filter.csv,
VALDIR/series_mea_filter_profile.csv and prints a summary.
"""
import csv, math, random, sys
from collections import Counter, defaultdict
from pathlib import Path

VAL = Path(sys.argv[1])
FR = ["disarmament", "peaceful_use", "option_open", "discrimination", "deterrence_weapon", "security_threat", "autonomy"]
POS = ["pro_bomb", "keep_option", "disarmament", "critical_of_tests", "peaceful_only"]
ERAS = [("1962-68", 1962, 1968), ("1969-79", 1969, 1979), ("1980-89", 1980, 1989),
        ("1990-93", 1990, 1993), ("1994-97", 1994, 1997), ("1998-99", 1998, 1999)]
era_of = lambda y: next(e for e, a, b in ERAS if a <= y <= b)
WEAPON_STANCES = {"pro_bomb", "keep_option", "disarmament", "critical_of_tests"}
WEAPON_FRAMES = ["disarmament", "option_open", "discrimination", "deterrence_weapon", "security_threat"]

meta = {}
for name in ("sample.csv", "sample2.csv"):
    for r in csv.DictReader(open(VAL / name, encoding="utf-8")):
        meta[r["code_id"]] = r
if (VAL / "voice_fix.csv").exists():
    for r in csv.DictReader(open(VAL / "voice_fix.csv", encoding="utf-8")):
        meta[r["code_id"]].update(voice=r["voice"], party=r["party"], side=r["side"])
item = {r["code_id"]: r for r in csv.DictReader(open(VAL / "mea_passage_items.csv", encoding="utf-8"))}

rows = []
for name in ("gold.csv", "gold2.csv"):
    for g in csv.DictReader(open(VAL / name, encoding="utf-8")):
        m = meta[g["code_id"]]
        if m["voice"] == "near_miss":
            continue
        g.update(year=int(m["year"]), era=era_of(int(m["year"])), voice=m["voice"])
        g["group"] = "members" if g["voice"] in ("LS_member", "RS_member") else g["voice"]
        if g["group"] == "MEA":
            it = item[g["code_id"]]
            g["speaker_class"], g["audience"], g["straddle"] = it["speaker_class"], it["audience"], it["straddle"]
        rows.append(g)
rel = [r for r in rows if r["relevant"] == "yes" and (r["stance"] in WEAPON_STANCES or any(r[f] == "1" for f in WEAPON_FRAMES))]


def fdist(rs):
    c = Counter()
    for r in rs:
        for f in FR:
            c[f] += r[f] == "1"
    t = sum(c.values())
    return [c[f] / t if t else 0 for f in FR], t


def sdist(rs, cats):
    c = Counter(r["stance"] for r in rs if r["stance"] in cats)
    t = sum(c.values())
    return [c[k] / t if t else 0 for k in cats], t


def jsd(p, q):
    m = [(a + b) / 2 for a, b in zip(p, q)]
    kl = lambda x, y: sum(a * math.log2(a / b) for a, b in zip(x, y) if a > 0)
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def gap(a, b, kind, n=1000, seed=20261026):
    f = (lambda rs: fdist(rs)) if kind == "frames" else (lambda rs: sdist(rs, POS))
    (p, tp), (q, tq) = f(a), f(b)
    if not (tp and tq):
        return float("nan"), float("nan"), float("nan")
    point = jsd(p, q)
    rnd = random.Random(seed); v = []
    for _ in range(n):
        sa = [rnd.choice(a) for _ in a]; sb = [rnd.choice(b) for _ in b]
        (p, tp), (q, tq) = f(sa), f(sb)
        if tp and tq:
            v.append(jsd(p, q))
    v.sort()
    return round(point, 3), round(v[int(.05 * len(v))], 3), round(v[int(.95 * len(v)) - 1], 3)


VARIANTS = {
    "all": lambda r: True,
    "indian_exec": lambda r: r["speaker_class"] == "indian_exec",
    "indian_exec_no_straddle": lambda r: r["speaker_class"] == "indian_exec" and r["straddle"] == "0",
    "indian_exec+joint": lambda r: r["speaker_class"] in ("indian_exec", "joint"),
    "exec_multilateral": lambda r: r["speaker_class"] == "indian_exec" and r["audience"] == "multilateral",
    "exec_not_multilateral": lambda r: r["speaker_class"] == "indian_exec" and r["audience"] != "multilateral",
}
cell = defaultdict(list)
for r in rel:
    cell[(r["group"], r["era"])].append(r)

out, prof = [], []
for v, keep in VARIANTS.items():
    for e, _, _ in ERAS:
        mea = [r for r in cell[("MEA", e)] if keep(r)]
        mem, mins = cell[("members", e)], cell[("minister", e)]
        rec = {"variant": v, "era": e, "n_mea": len(mea), "n_members": len(mem), "n_ministers": len(mins)}
        for kind in ("frames", "stance"):
            for lab, a, b in (("mea_mem", mea, mem), ("mea_min", mea, mins)):
                pt, lo, hi = gap(a, b, kind)
                rec[f"{kind}_{lab}"], rec[f"{kind}_{lab}_lo"], rec[f"{kind}_{lab}_hi"] = pt, lo, hi
        out.append(rec)
        p, t = fdist(mea)
        sc = Counter(r["stance"] for r in mea)
        prof.append({"variant": v, "era": e, "n_mea": len(mea), "frame_uses": t,
                     **{f"frame_{f}": round(x, 3) for f, x in zip(FR, p)},
                     **{f"stance_{k}": sc[k] for k in POS + ["neutral", "other_country"]}})

for name, recs in (("series_gap_mea_filter.csv", out), ("series_mea_filter_profile.csv", prof)):
    with open(VAL / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)

# composition of the relevant MEA passages
comp = Counter((r["era"], r["speaker_class"]) for r in rel if r["group"] == "MEA")
print("relevant MEA passages by era x speaker_class")
for e, _, _ in ERAS:
    tot = sum(v for (ee, _), v in comp.items() if ee == e)
    print(e, tot, {k: v for (ee, k), v in sorted(comp.items()) if ee == e})
print("\nframes MEA-members (90% CI) | stance MEA-members | n_mea")
for v in VARIANTS:
    print("--", v)
    for r in out:
        if r["variant"] == v:
            print(f"  {r['era']}  {r['frames_mea_mem']:.3f} ({r['frames_mea_mem_lo']}-{r['frames_mea_mem_hi']})"
                  f"  stance {r['stance_mea_mem']:.3f}  n={r['n_mea']}")
