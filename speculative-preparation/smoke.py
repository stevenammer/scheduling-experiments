import time
from sim import make_episode, simulate, summarize
from policies import reactive, top_k, deadline_value, oracle
eps = [make_episode(s, "A") for s in range(1000, 1010)]
for name, pol, orc in [("reactive", reactive(), False), ("top2", top_k(2), False), ("deadline", deadline_value(1.0, 0.1), False), ("oracle", oracle(), True)]:
    t0 = time.time(); rs = [simulate(e, pol, oracle=orc) for e in eps]; d = time.time() - t0
    print(name, {k: round(v, 3) for k, v in summarize(rs).items()}, f"{d:.1f}s")
