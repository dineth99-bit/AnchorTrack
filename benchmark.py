"""Head-to-head benchmark: RIPPLE flow-blend vs AnchorTrack on synthetic videos.

Two protocols, identical inputs (same DIS flow, same clicks) for both methods:

1. fixed gap   - clicks every N frames, report APP.
2. correction loop - start with one click on frame 0, then add clicks one at a time
   (k = 0..kmax), choosing the next frame by one of two simulated users:
     oracle : an ideal user who always fixes the currently worst frame
     guided : the user clicks whatever frame the tool suggests
              (AnchorTrack: least-certain frame; RIPPLE: largest forward/backward
              disagreement, the most natural signal its output offers)
   Every click lands on ground truth plus N(0, 0.5 px) noise, same noise for both.

Usage:
    python benchmark.py --seeds 1 2 --out results
    python summarize.py results
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from anchortrack import synth
from anchortrack.baseline import flow_blend_disagreement, ripple_flow_blend
from anchortrack.flow import dis_flow
from anchortrack.metrics import app
from anchortrack.tracker import AnchorTracker, Params, detect_blobs


class Ripple:
    name = "ripple"

    def __init__(self, frames, flows, **_):
        self.flows = flows
        self.anchors = {}

    def add_anchor(self, t, x, y):
        self.anchors[int(t)] = (float(x), float(y))

    def _A(self):
        return sorted((t, x, y) for t, (x, y) in self.anchors.items())

    def solve(self):
        return ripple_flow_blend(self.flows, self._A())

    def suggest(self):
        return int(np.argmax(flow_blend_disagreement(self.flows, self._A())))


class Ours:
    name = "anchortrack"

    def __init__(self, frames, flows, object_radius, detections):
        self.trk = AnchorTracker(frames, flows, Params(object_radius=object_radius), detections=detections)

    def add_anchor(self, t, x, y):
        self.trk.add_anchor(t, x, y)

    def solve(self):
        return self.trk.solve()

    def suggest(self):
        return self.trk.suggest()


METHODS = [Ripple, Ours]


def run_video(name, seed, n_tracks, kmax, gaps, click_noise=0.5):
    v = synth.make(name, seed)
    flows = dis_flow(v.frames)
    dets = detect_blobs(v.frames, v.object_radius)
    T = v.frames.shape[0]
    out = {"regime": name, "seed": seed, "T": T, "tracks": []}
    for ti, gt in enumerate(v.tracks[:n_tracks]):
        rng = np.random.default_rng(1000 * seed + ti)
        noise = rng.normal(0, click_noise, (T, 2)).astype(np.float32)
        click = lambda t: (t, *(gt[t] + noise[t]))                       # noqa: E731
        rec = {"fixed": {}, "loop": {}, "time": {}}
        for M in METHODS:
            kw = dict(object_radius=v.object_radius, detections=dets)
            # fixed gap
            for g in gaps:
                m = M(v.frames, flows, **kw)
                for t in range(0, T, g):
                    m.add_anchor(*click(t))
                rec["fixed"].setdefault(str(g), {})[M.name] = app(gt, m.solve())
            # correction loop
            solve_time, n_solves = 0.0, 0
            for user in ("oracle", "guided"):
                m = M(v.frames, flows, **kw)
                m.add_anchor(*click(0))
                used, curve = {0}, []
                for k in range(kmax + 1):
                    t0 = time.perf_counter()
                    path = m.solve()
                    solve_time += time.perf_counter() - t0
                    n_solves += 1
                    curve.append(app(gt, path))
                    if k == kmax:
                        break
                    if user == "oracle":
                        err = np.linalg.norm(path - gt, axis=1)
                        err[list(used)] = -1
                        t_next = int(np.argmax(err))
                    else:
                        t_next = m.suggest()
                        if t_next in used:                       # fall back: biggest gap midpoint
                            u = sorted(used | {T - 1})
                            i = int(np.argmax(np.diff(u)))
                            t_next = (u[i] + u[i + 1]) // 2
                    used.add(t_next)
                    m.add_anchor(*click(t_next))
                rec["loop"].setdefault(user, {})[M.name] = curve
            rec["time"][M.name] = solve_time / max(1, n_solves)
        out["tracks"].append(rec)
        f = rec["loop"]
        print(f"  {name} s{seed} track {ti}: oracle k=5 ripple {f['oracle']['ripple'][5]:.3f} "
              f"ours {f['oracle']['anchortrack'][5]:.3f} | guided k=5 ripple {f['guided']['ripple'][5]:.3f} "
              f"ours {f['guided']['anchortrack'][5]:.3f}", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--regimes", nargs="+", default=list(synth.REGIMES))
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2])
    ap.add_argument("--tracks", type=int, default=5)
    ap.add_argument("--kmax", type=int, default=15)
    ap.add_argument("--gaps", nargs="+", type=int, default=[25, 50])
    ap.add_argument("--out", default="results")
    ap.add_argument("--budget", type=float, default=1e9, help="stop starting new videos after this many seconds")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    start = time.time()
    for seed in a.seeds:
        for name in a.regimes:
            f = out / f"{name}_s{seed}.json"
            if f.exists():
                continue
            if time.time() - start > a.budget:
                print("budget reached; rerun to continue", flush=True)
                return
            t0 = time.time()
            res = run_video(name, seed, a.tracks, a.kmax, a.gaps)
            f.write_text(json.dumps(res))
            print(f"done {name} seed {seed} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
