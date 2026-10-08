"""Turn results/*.json into markdown tables and a figure."""
import json
import sys
from pathlib import Path

import numpy as np

REG = ["pinned", "neural", "freely", "sperm"]


def load(d):
    by = {}
    for f in sorted(Path(d).glob("*.json")):
        r = json.loads(f.read_text())
        by.setdefault(r["regime"], []).extend(r["tracks"])
    return by


def clicks_to(curve, target=0.9):
    c = np.asarray(curve)
    hit = np.flatnonzero(c >= target)
    return int(hit[0]) if len(hit) else None


def main(d="results"):
    by = load(d)
    regs = [r for r in REG if r in by]
    n = {r: len(by[r]) for r in regs}
    L = []
    L.append("| Video type | tracks | RIPPLE (click every 25) | AnchorTrack (25) | RIPPLE (every 50) | AnchorTrack (50) |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for r in regs:
        g = lambda gap, m: 100 * np.mean([t["fixed"][gap][m] for t in by[r]])  # noqa: E731
        L.append(f"| {r} | {n[r]} | {g('25','ripple'):.1f}% | **{g('25','anchortrack'):.1f}%** | {g('50','ripple'):.1f}% | **{g('50','anchortrack'):.1f}%** |")
    L.append("")
    for user in ("oracle", "guided"):
        L.append(f"**Correction loop, user = {user}** (APP after k extra clicks; clicks needed to reach 90%, '>12' = never)\n")
        L.append("| Video type | method | k=0 | k=3 | k=6 | k=12 | clicks to 90% (median) |")
        L.append("|---|---|---:|---:|---:|---:|---:|")
        for r in regs:
            for m, lab in (("ripple", "RIPPLE"), ("anchortrack", "AnchorTrack")):
                C = np.array([t["loop"][user][m] for t in by[r]])
                ks = [clicks_to(c) for c in C]
                ks_num = [k if k is not None else 99 for k in ks]
                med = np.median(ks_num)
                meds = ">12" if med > 12 else f"{med:g}"
                L.append(f"| {r} | {lab} | {100*C[:,0].mean():.1f}% | {100*C[:,3].mean():.1f}% | "
                         f"{100*C[:,6].mean():.1f}% | {100*C[:,12].mean():.1f}% | {meds} |")
        L.append("")
    L.append("Mean solve time per update (s): " + ", ".join(
        f"{r}: RIPPLE {np.mean([t['time']['ripple'] for t in by[r]]):.3f} / AnchorTrack {np.mean([t['time']['anchortrack'] for t in by[r]]):.2f}"
        for r in regs))
    txt = "\n".join(L)
    print(txt)
    Path(d, "summary.md").write_text(txt + "\n")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(1, len(regs), figsize=(3.2 * len(regs), 3.0), sharey=True)
    for a, r in zip(np.atleast_1d(ax), regs):
        for m, col, lab in (("ripple", "#888", "RIPPLE"), ("anchortrack", "#d1495b", "AnchorTrack")):
            for user, ls in (("oracle", "-"), ("guided", "--")):
                C = np.array([t["loop"][user][m] for t in by[r]]) * 100
                a.plot(np.arange(C.shape[1]), C.mean(0), ls, color=col, label=f"{lab} ({user})")
        a.set_title(r); a.set_xlabel("extra clicks"); a.grid(alpha=.3); a.set_ylim(0, 100)
    np.atleast_1d(ax)[0].set_ylabel("APP (%)")
    np.atleast_1d(ax)[-1].legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(Path(d, "app_vs_clicks.png"), dpi=150)


if __name__ == "__main__":
    main(*sys.argv[1:])
