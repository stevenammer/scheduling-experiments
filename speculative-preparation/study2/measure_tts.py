"""Measure real Piper render time vs audio length for every sentence in replies.json on this CPU (Intel N100).
usage: <voice-poc venv python> measure_tts.py OUT.json [threads] [order_seed] [passes]
One ONNX intra-op thread = one render worker. Run several copies at once to measure contention."""
import json, os, random, sys, time
import onnxruntime as ort
from piper import PiperVoice

MODEL = os.path.expanduser("~/organize/call-center-future-2026-10-19/voice-poc/models/piper/en_US-lessac-medium.onnx")
out, threads = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
seed, passes = (int(sys.argv[3]) if len(sys.argv) > 3 else 0), (int(sys.argv[4]) if len(sys.argv) > 4 else 1)
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "replies.json")))
items = []
for i, r in enumerate(d["replies"]):
    for j, s in enumerate(r["core"]):
        items.append({"reply": i, "part": "head" if j == 0 else "core_rest", "text": s})
    items.append({"reply": i, "part": "exit", "text": r["exit"]})
for b in d["bridges"]:
    items.append({"reply": -1, "part": "bridge", "text": b})
v = PiperVoice.load(MODEL)
so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1
v.session = ort.InferenceSession(MODEL, sess_options=so, providers=["CPUExecutionProvider"])
sr = v.config.sample_rate
for _ in v.synthesize("Warm up line."):
    pass
rows = []
rng = random.Random(seed)
load0 = os.getloadavg()[0]
for p in range(passes):
    order = list(range(len(items))); rng.shuffle(order)
    for k in order:
        it = items[k]
        t0 = time.perf_counter(); n = 0
        for ch in v.synthesize(it["text"]):
            n += len(ch.audio_float_array)
        dt = time.perf_counter() - t0
        rows.append({**it, "pass": p, "render_s": dt, "audio_s": n / sr, "rtf": dt / (n / sr)})
json.dump({"threads": threads, "seed": seed, "load_before": load0, "load_after": os.getloadavg()[0],
           "cpu": "Intel N100", "model": "piper en_US-lessac-medium", "rows": rows}, open(out, "w"), indent=0)
print(out, len(rows), "rows; median rtf", sorted(r["rtf"] for r in rows)[len(rows) // 2])
