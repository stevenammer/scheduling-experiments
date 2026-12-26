"""Study 5: real N100, real Piper, 3 workers, N = 8, 10, 12 calls, seeds 5600-5603, interleaved (seed, N, policy)."""
import json, multiprocessing as mp, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", "../study2", "../study3"):
    sys.path.insert(0, os.path.join(HERE, p))
import sim3, policies2 as P2, rt_harness as R


def main():
    out = os.path.join(HERE, "results/real_sweep.json")
    pols = {"reactive": P2.reactive(), "whole_replies": P2.top_k(6), "first_sentence_only": P2.first_sentence_only(0.0)}
    W = 3
    inqs, outq = [mp.Queue() for _ in range(W)], mp.Queue()
    for q in inqs:
        mp.Process(target=R.worker, args=(q, outq), daemon=True).start()
    for _ in range(W):
        assert outq.get()[0] == "ready"
    rows = []
    for s in range(5600, 5604):
      for N in (8, 10, 12):
        ep = sim3.make_episode(s, N)
        for name, fn in pols.items():
            load = os.getloadavg()[0]
            r, renders, wall = R.run_episode(ep, fn, inqs, outq)
            rows.append({"seed": s, "N": N, "policy": name, "lat": r.latencies, "dead": r.dead_air, "rendered_real_s": r.rendered,
                         "wall_s": wall, "load": load})
            print(s, N, name, round(sorted(r.latencies)[int(0.95 * (len(r.latencies) - 1))], 3), "wall", round(wall), flush=True)
            json.dump({"family": "C8/C10/C12", "rows": rows}, open(out, "w"))
    for q in inqs:
        q.put(None)


if __name__ == "__main__":
    main()
