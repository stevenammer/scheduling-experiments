"""Identification: does real Piper on the N100 satisfy Corollary 2's condition, and with what slack?
For each of the 30 corpus replies (head, rest, exit), using measured render and audio times."""
import json, glob, statistics as st
def load(files):
    rows = [r for f in files for r in json.load(open(f))["rows"]]
    by = {}
    for r in rows:
        by.setdefault((r["reply"], r["part"]), []).append(r)
    return by
out = {}
for label, files in (("solo", ["../study2/results/tts_solo.json"]), ("2 at once", glob.glob("../study2/results/tts_c2_*.json")), ("3 at once", glob.glob("../study2/results/tts_c3_*.json"))):
    by = load(files); slacks = []; stalls = 0
    for i in range(30):
        h, rest, ex = by[(i, "head")], by[(i, "core_rest")], by[(i, "exit")]
        # worst case over measured passes: slowest render, shortest audio
        r2, r3 = max(x["render_s"] for x in rest), max(x["render_s"] for x in ex)
        p1, p2 = min(x["audio_s"] for x in h), min(x["audio_s"] for x in rest)
        slack = min(p1 - r2, (p1 + p2) - (r2 + r3))
        slacks.append(slack); stalls += slack < 0
    out[label] = {"replies": 30, "stall_free": 30 - stalls, "slack_min_s": min(slacks), "slack_median_s": st.median(slacks)}
    print(f"{label:10s} condition holds for {30 - stalls}/30 replies; slack min {min(slacks):.2f} s, median {st.median(slacks):.2f} s")
json.dump(out, open("identify_result.json", "w"), indent=1)
