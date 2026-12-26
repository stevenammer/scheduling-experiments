import json
P = json.load(open("results/predictions.json"))
D = json.load(open("results/real_sweep.json"))["rows"]
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
out, ok, cells = {}, 0, 0
for N in (8, 10, 12):
    for pol in ("reactive", "whole_replies", "first_sentence_only"):
        rs = [r for r in D if r["N"] == N and r["policy"] == pol]
        if not rs:
            continue
        real = p95([x for r in rs for x in r["lat"]]); dead = sum(x for r in rs for x in r["dead"]) / sum(len(r["dead"]) for r in rs)
        pr = P[f"{N} {pol}"]["p95"]; err = abs(pr - real) / real; cells += 1; ok += err <= 0.15
        out[f"{N} {pol}"] = {"real_p95": real, "pred_p95": pr, "rel_err": err, "real_dead": dead, "episodes": len(rs),
                             "load": sum(r["load"] for r in rs) / len(rs), "real_render_s": sum(r["rendered_real_s"] for r in rs)}
        print(f"N={N:2d} {pol:20s} real {real:.3f} pred {pr:.3f} err {err*100:5.1f}% dead {dead:.3f} load {out[f'{N} {pol}']['load']:.1f} eps {len(rs)}")
g1 = ok >= 7 and cells == 9
g2 = all(out[f"{N} first_sentence_only"]["real_p95"] < out[f"{N} whole_replies"]["real_p95"] for N in (8, 10) if f"{N} whole_replies" in out)
cap = {pol: max([N for N in (8, 10, 12) if f"{N} {pol}" in out and out[f"{N} {pol}"]["real_p95"] <= 1.006] or [0]) for pol in ("reactive", "whole_replies", "first_sentence_only")}
res = {"cells": out, "gate1_accuracy": g1, "cells_within_15pct": ok, "gate2_direction": g2, "real_capacity": cap}
print("within 15%:", ok, "of", cells, "| gate1", g1, "| gate2", g2, "| capacity", cap)
json.dump(res, open("results/sweep_analysis.json", "w"), indent=1)
