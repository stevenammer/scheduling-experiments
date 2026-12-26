"""Study 7 real run (copied from study2/rt_harness.py, then changed: leak-free predictor via sim7, renders running at
once logged at every render start, extra wait beyond the bridge recorded per turn). Original docstring:
Real-CPU check: the study 2 episode logic on a wall clock, with every render a real Piper synthesis in a worker
process on this machine. Callers are scripted (same predictor model as the simulator); audio isn't played aloud, its
real length sets the playback timeline. usage: <voice-poc venv python> rt_harness.py OUT.json"""
import json, multiprocessing as mp, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for _p in ("../study2", "../study3", "../study5"):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), _p))
import sim2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import sim7  # noqa: E402  installs the leak-free predictor
from sim import DT, _cond_remaining_table
import policies2 as P2

MODEL = os.path.expanduser("~/organize/call-center-future-2026-10-19/voice-poc/models/piper/en_US-lessac-medium.onnx")


def worker(inq, outq):
    import onnxruntime as ort
    from piper import PiperVoice
    v = PiperVoice.load(MODEL)
    so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
    v.session = ort.InferenceSession(MODEL, sess_options=so, providers=["CPUExecutionProvider"])
    for _ in v.synthesize("Warm up line."):
        pass
    outq.put(("ready", 0, 0))
    while True:
        job = inq.get()
        if job is None:
            return
        key, text = job
        t0 = time.monotonic(); n = 0
        for ch in v.synthesize(text):
            n += len(ch.audio_float_array)
        outq.put((key, time.monotonic(), n / v.config.sample_rate, time.monotonic() - t0))


def run_episode(ep, policy, inqs, outq):
    g, fam = ep.graph, ep.fam
    rem_table = _cond_remaining_table(fam["turn_med"], fam["turn_sig"])
    W, n = fam["workers"], len(ep.calls)
    play = dict(g.play)  # estimates until a sentence is really rendered, then its real length
    res = sim2.Result()
    ph, ti, t_phase = ["wait"] * n, [0] * n, list(ep.starts)
    agent_end, cache, inprog = [0.0] * n, [dict() for _ in range(n)], {}
    busy, reactive, pending, used = [None] * W, [], [None] * n, [set() for _ in range(n)]
    renders, concurrency, gaps = [], [], []
    T0 = time.monotonic()
    while any(p != "done" for p in ph):
        while not outq.empty():
            key, tdone, audio_s, rs = outq.get()
            c, k, sgm = key
            cache[c][(k, sgm)] = tdone - T0
            play[(c, k, sgm)] = audio_s
            res.rendered += rs; renders.append(rs)
            del inprog[key]
            busy[busy.index(key)] = None
        t = time.monotonic() - T0
        for c in range(n):
            if ph[c] == "wait" and t >= t_phase[c]:
                ph[c], t_phase[c] = "caller", t
            elif ph[c] == "caller":
                turn = ep.calls[c][ti[c]]
                if t - t_phase[c] >= turn.length:
                    end = t_phase[c] + turn.length
                    segs = g.pieces[turn.state][turn.act]
                    dl = end + g.bridge_play[turn.act]
                    for sgm in segs:
                        if (ti[c], sgm) not in cache[c] and (c, ti[c], sgm) not in inprog:
                            reactive.append((dl, c, ti[c], sgm))
                        dl += play.get((c, ti[c], sgm), g.play[sgm])
                    pending[c] = (end, turn, segs)
                    ph[c], t_phase[c] = "agent", end
            elif ph[c] == "agent" and pending[c] is not None:
                end, turn, segs = pending[c]
                if all((ti[c], s) in cache[c] for s in segs):
                    gg = sim2.Graph(0, 0, [], [], [], [], {}, {s: play[(c, ti[c], s)] for s in segs}, g.bridge_play)
                    lat, dead, reply_end = sim2.playback(gg, end, turn.act, segs, [cache[c][(ti[c], s)] for s in segs])
                    for s in segs:
                        used[c].add((ti[c], s))
                    gaps.append(max(0.0, lat - g.bridge_play[turn.act]) if segs else 0.0)
                    res.latencies.append(lat); res.dead_air.append(dead); res.zero_wait += dead <= 1e-9
                    pending[c], agent_end[c] = None, reply_end
                    if g.nxt[turn.state][turn.act] < 0 or ti[c] + 1 >= len(ep.calls[c]):
                        ph[c] = "done_after"
                    else:
                        ti[c] += 1
            if ph[c] == "agent" and pending[c] is None and t >= agent_end[c]:
                ph[c], t_phase[c] = "caller", agent_end[c]
            if ph[c] == "done_after" and t >= agent_end[c]:
                ph[c] = "done"
        for w in range(W):
            if busy[w] is not None:
                continue
            reactive = [r for r in reactive if (r[2], r[3]) not in cache[r[1]] and (r[1], r[2], r[3]) not in inprog]
            key = None
            if reactive:
                reactive.sort(); _, c, k, sgm = reactive.pop(0); key = (c, k, sgm)
            else:
                best = 0.0
                for c in range(n):
                    for kk, feats in sim2._candidates(ep, c, ph[c], ti[c], t, t_phase[c], agent_end[c], pending[c], cache[c], inprog, rem_table, False):
                        sc = policy(feats)
                        if sc > best:
                            best, key = sc, kk
            if key is not None:
                inprog[key] = t; busy[w] = key
                concurrency.append(sum(1 for b in busy if b is not None))
                inqs[w].put((key, g.text[key[2]]))
        time.sleep(max(0.0, DT - ((time.monotonic() - T0) - t)))
    # drain stragglers so the next episode starts clean
    while any(b is not None for b in busy):
        key, tdone, audio_s, rs = outq.get()
        c, k, sgm = key; cache[c][(k, sgm)] = tdone - T0; res.rendered += rs
        busy[busy.index(key)] = None
    for c in range(n):
        for (k, sgm), _ in cache[c].items():
            if (k, sgm) not in used[c]:
                res.wasted += g.cost[sgm]
    res.first_gap, res.concurrency = gaps, concurrency
    return res, renders, time.monotonic() - T0


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/real7.json")
    P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/prediction7.json")))
    N, k, th = P["N"], P["k"], P["theta"]
    pols = {"reactive": P2.reactive(), "whole": P2.top_k(k), "first": P2.first_sentence_only(th)}
    names = list(pols)
    W = 3
    inqs, outq = [mp.Queue() for _ in range(W)], mp.Queue()
    for q in inqs:
        mp.Process(target=worker, args=(q, outq), daemon=True).start()
    for _ in range(W):
        assert outq.get()[0] == "ready"
    rows = []
    for i, s in enumerate(range(5800, 5812)):
        ep = sim7.make_episode(s, N)
        order = names[i % 3:] + names[:i % 3]          # Latin square: each policy first, second and third equally often
        for name in order:
            load = os.getloadavg()[0]
            r, renders, wall = run_episode(ep, pols[name], inqs, outq)
            rows.append({"seed": s, "N": N, "policy": name, "position": order.index(name), "lat": r.latencies,
                         "extra": r.first_gap, "dead": r.dead_air, "rendered_real_s": r.rendered, "renders": renders,
                         "concurrency": r.concurrency, "wall_s": wall, "load": load})
            print(s, name, "extra mean", round(sum(r.first_gap) / len(r.first_gap), 3), "wall", round(wall), flush=True)
            json.dump({"study": 7, "N": N, "k": k, "theta": th, "rows": rows}, open(out, "w"))
    for q in inqs:
        q.put(None)


if __name__ == "__main__":
    main()
