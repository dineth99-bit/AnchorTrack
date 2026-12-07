# AnchorTrack

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24913811.svg)](https://doi.org/10.5281/zenodo.24913811)

Sparse-click point tracking for microscopy video. You click where an object is on a few frames. AnchorTrack fills in every other frame and tells you which frame to check next.

It is a drop-in upgrade of the CPU interpolation in [RIPPLE v1.0.0](https://github.com/wadduwagelab/ripple/releases/tag/v1.0.0). It uses the same OpenCV DIS optical flow and the same clicks, and adds an appearance-aware global solver on top. AnchorTrack is not affiliated with the RIPPLE authors. `anchortrack/baseline.py` is a line-by-line port of RIPPLE's `segment_flow_blend` (MIT License, © the RIPPLE authors), kept so the comparison is apples to apples.

## Why RIPPLE's interpolation breaks

Between two clicks, RIPPLE pushes the point forward along the optical flow from the first click and backward from the second, then cross-fades the two paths. The image itself is never consulted again. When the flow is wrong, the track is wrong until the user clicks again. That happens with small or fast objects, sudden swim strokes, and blinking cells. In the RIPPLE paper, the sperm and freely-swimming datasets needed corrections on most frames to reach 95% accuracy.

## What AnchorTrack does differently

1. **Appearance anchoring.** Every click also stores a small template of what the object looks like. Each in-between frame is scored by normalized cross-correlation against the templates of the two surrounding clicks. This pulls the path back onto the object instead of letting it drift.

2. **A global solve, not a blend.** For each frame it gathers candidate positions: a dense window around the current estimate, the RIPPLE flow-blend position itself, and (when needed) blob detections further away. A Viterbi pass then picks the one path between the two clicks that best balances "looks like the object" against "moves the way the flow says". The flow term is truncated, so the solver can overrule flow that is simply wrong.

3. **Self-calibration from your own clicks.** Each click is free ground truth, so the tracker pushes every click along the flow to the next click and measures the miss.
   - If the miss is small, the flow is trusted tightly and the search stays local. This matters for dense neuron fields, where long-range search would hop onto lookalike neighbors.
   - If the miss is large, the flow is loosened, far-away blob detections become candidates, and a second pass lets the object keep its recent velocity. This is what rescues fast swimmers.

   No settings to tune per dataset beyond a rough object radius.

4. **"Click here next."** Forward and backward Viterbi passes give min-marginals: for each frame, how much worse the best path would be if forced somewhere else. A small margin means the frame is ambiguous. `suggest()` returns the most ambiguous frame, so your next click lands where it helps most.

Everything runs on CPU with NumPy, SciPy, and OpenCV.

## Results (synthetic data, held-out seeds)

Four synthetic regimes loosely modeled on the paper's datasets:
- **pinned:** tethered tissue with small contractions.
- **neural:** dense blinking GCaMP-like cells in deforming tissue.
- **freely:** swim pulses with sudden jumps and rotation.
- **sperm:** small fast particles on wobbling circular paths.

Each regime has 200 frames at 256×256, with 4 tracks per video × 2 videos = 8 tracks. The score is APP, the same metric RIPPLE's paper uses (fraction of frames within 1/2/4/8/16 px, averaged). Clicks land on ground truth plus 0.5 px of random noise, and both methods receive identical clicks and identical flow.

Settings were chosen on seed 0. Every number below comes from seeds 1 and 2, which were never used for tuning.

**Clicks at fixed intervals**

| Video type | RIPPLE (click every 25 frames) | AnchorTrack (25) | RIPPLE (every 50) | AnchorTrack (50) |
|---|---:|---:|---:|---:|
| pinned | 96.2% | **98.0%** | 93.0% | **97.8%** |
| neural | 84.3% | **93.0%** | 81.0% | **91.6%** |
| freely | 88.4% | **93.7%** | 87.8% | **91.2%** |
| sperm | 22.1% | **75.9%** | 13.4% | **43.2%** |

**Correction loop.** Start with one click on frame 0, then add clicks one at a time. Two simulated users are compared:
- **Oracle:** an ideal user who always fixes the currently worst frame.
- **Guided:** a user who clicks whatever frame the tool suggests.

For AnchorTrack, "guided" uses `suggest()`. As far as I could find, RIPPLE has no suggestion feature, so for RIPPLE I used the most natural signal its output offers: the frame where its forward and backward flow paths disagree most.

| Video type | Method | 1 click only | +3 clicks | +6 clicks | +12 clicks | Extra clicks to reach 90% (median) |
|---|---|---:|---:|---:|---:|---:|
| neural | RIPPLE, oracle user | 59.1% | 79.4% | 84.3% | 95.0% | 9.5 |
| neural | AnchorTrack, oracle user | **87.8%** | **92.5%** | **96.3%** | **97.5%** | **0.5** |
| neural | AnchorTrack, guided by `suggest()` | 87.8% | 92.9% | 93.5% | 92.7% | 0.5 |
| freely | RIPPLE, oracle user | 68.2% | 88.5% | 92.2% | **96.2%** | 3.5 |
| freely | AnchorTrack, oracle user | **81.8%** | **92.7%** | **95.9%** | 95.8% | **0.5** |
| freely | AnchorTrack, guided by `suggest()` | 81.8% | 91.3% | 93.1% | 95.4% | 0.5 |
| sperm | RIPPLE, oracle user | 3.4% | 12.3% | 19.9% | 37.4% | >12 |
| sperm | AnchorTrack, oracle user | **7.4%** | **47.2%** | **74.7%** | **94.3%** | **9** |
| sperm | AnchorTrack, guided by `suggest()` | 7.4% | 42.2% | 54.8% | 77.6% | >12 |

Full tables, including pinned and RIPPLE's guided numbers, are in `results/summary.md`. The curves are in `results/app_vs_clicks.png`.

**What the numbers say**
- The biggest gains come early. From a single click, AnchorTrack is far ahead on neural and freely.
- On sperm-like data, RIPPLE's interpolation is essentially unusable at these click budgets, while AnchorTrack reaches about 94% with 12 well-placed clicks.
- With many clicks, the two methods converge. On freely with 12 clicks, RIPPLE is marginally ahead (96.2% vs 95.8%).
- `suggest()` gets close to the ideal user on pinned, neural, and freely. On sperm it is clearly worse than an ideal user (77.6% vs 94.3% at 12 clicks), so there is room to improve it for fast particles.

**Speed.** One update takes about 0.3 s, or about 1.1 s on sperm, versus about 0.01 s for RIPPLE's blend. Both exclude the shared optical-flow step, and both were measured on one CPU core at 256×256×200. AnchorTrack is slower but still interactive. Its cost grows with the number of frames, not image size, because it only looks at crops.

## Honest caveats

- **These are synthetic videos I designed.** Even with held-out seeds, the generator may unintentionally suit this method. The real test is RIPPLE's own data (Clytia neural/pinned/freely, sperm QPM), which the authors share on request. Until then, treat these results as evidence the idea is worth testing, not proof that it beats RIPPLE.
- **Small evaluation.** There are 8 tracks per regime, with 200-frame videos. No occlusion or objects leaving the frame are modeled yet.
- **2D only.** For z-stacks, track on a max projection.
- **Reduced comparison.** The comparison is against RIPPLE's CPU path (DIS flow). RIPPLE's GPU modes (RAFT flow, LocoTrack) were not compared. AnchorTrack can take any flow field, so RAFT flow should help it too.
- **Two ideas that failed and were removed:** a strong appearance weight (it hopped onto neighboring cells) and a frame-to-frame patch-continuity term (it got stuck on smooth background).

## Install

```bash
pip install -r requirements.txt
```

## Use

```python
import tifffile                      # or any loader giving a (T, H, W) array
from anchortrack import AnchorTracker, Params

frames = tifffile.imread("video.tif")
trk = AnchorTracker(frames, params=Params(object_radius=3))   # rough object radius in px

trk.add_anchor(0, 120.5, 88.0)       # frame, x, y
path = trk.solve()                   # (T, 2) array of x, y

t = trk.suggest()                    # frame worth checking next
# ...look at frame t, click the true position (x, y)...
trk.add_anchor(t, x, y)
path = trk.solve()                   # only the affected segment is recomputed
conf = trk.confidence()              # per-frame margin; low = uncertain
```

The optical flow is computed once when the tracker is created. Pass `flows=` to reuse it across many tracks in the same video.

## Reproduce the benchmark

```bash
python benchmark.py --seeds 1 2 --tracks 4 --kmax 12 --out results
python summarize.py results
```

Each video takes about 1–2 minutes on one core. The script resumes where it left off.

## Layout

```
anchortrack/
  tracker.py    AnchorTracker: candidates, Viterbi, calibration, suggest()
  baseline.py   port of RIPPLE's segment_flow_blend (reference)
  flow.py       DIS optical flow + bilinear sampling
  metrics.py    APP, identical to RIPPLE's paper code
  synth.py      synthetic microscopy generator with ground truth
benchmark.py    head-to-head protocols
summarize.py    tables + figure
results/        raw JSON, summary.md, app_vs_clicks.png
```
