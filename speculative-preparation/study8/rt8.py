"""Study 8: powered replication on the real N100 using study 7's harness. See PREREGISTRATION_STUDY8.md."""
import json, multiprocessing as mp, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "study7"))
import rt7  # installs the leak-free predictor and path setup
from rt7 import run_episode, worker, sim7, P2


def main():
    P = json.load(open(os.path.join(HERE, "..", "study7", "results", "prediction7.json")))
    N, k, th = P["N"], P["k"], P["theta"]
    assert (N, k, th) == (10, 9, 0.06), (N, k, th)
    pols = {"whole": P2.top_k(k), "first": P2.first_sentence_only(th)}
    W = 3
    inqs, outq = [mp.Queue() for _ in range(W)], mp.Queue()
    for q in inqs:
        mp.Process(target=worker, args=(q, outq), daemon=True).start()
    for _ in range(W):
        assert outq.get()[0] == "ready"
    rows, out = [], os.path.join(HERE, "results", "real8.json")
    for s in range(5900, 5930):
        ep = sim7.make_episode(s, N)
        order = ["whole", "first"] if s % 2 == 0 else ["first", "whole"]
        for name in order:
            load = os.getloadavg()[0]
            r, renders, wall = run_episode(ep, pols[name], inqs, outq)
            rows.append({"seed": s, "N": N, "policy": name, "position": order.index(name), "lat": r.latencies, "extra": r.first_gap,
                         "dead": r.dead_air, "rendered_real_s": r.rendered, "renders": renders, "concurrency": r.concurrency,
                         "wall_s": wall, "load": load})
            print(s, name, round(sum(r.first_gap) / len(r.first_gap), 3), "wall", round(wall), flush=True)
            json.dump({"study": 8, "N": N, "k": k, "theta": th, "rows": rows}, open(out, "w"))
    for q in inqs:
        q.put(None)


if __name__ == "__main__":
    main()
