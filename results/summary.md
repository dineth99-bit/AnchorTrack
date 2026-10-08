| Video type | tracks | RIPPLE (click every 25) | AnchorTrack (25) | RIPPLE (every 50) | AnchorTrack (50) |
|---|---:|---:|---:|---:|---:|
| pinned | 8 | 96.2% | **98.0%** | 93.0% | **97.8%** |
| neural | 8 | 84.3% | **93.0%** | 81.0% | **91.6%** |
| freely | 8 | 88.4% | **93.7%** | 87.8% | **91.2%** |
| sperm | 8 | 22.1% | **75.9%** | 13.4% | **43.2%** |

**Correction loop, user = oracle** (APP after k extra clicks; clicks needed to reach 90%, '>12' = never)

| Video type | method | k=0 | k=3 | k=6 | k=12 | clicks to 90% (median) |
|---|---|---:|---:|---:|---:|---:|
| pinned | RIPPLE | 83.9% | 95.9% | 98.3% | 99.6% | 1 |
| pinned | AnchorTrack | 96.7% | 97.8% | 98.4% | 99.5% | 0 |
| neural | RIPPLE | 59.1% | 79.4% | 84.3% | 95.0% | 9.5 |
| neural | AnchorTrack | 87.8% | 92.5% | 96.3% | 97.5% | 0.5 |
| freely | RIPPLE | 68.2% | 88.5% | 92.2% | 96.2% | 3.5 |
| freely | AnchorTrack | 81.8% | 92.7% | 95.9% | 95.8% | 0.5 |
| sperm | RIPPLE | 3.4% | 12.3% | 19.9% | 37.4% | >12 |
| sperm | AnchorTrack | 7.4% | 47.2% | 74.7% | 94.3% | 9 |

**Correction loop, user = guided** (APP after k extra clicks; clicks needed to reach 90%, '>12' = never)

| Video type | method | k=0 | k=3 | k=6 | k=12 | clicks to 90% (median) |
|---|---|---:|---:|---:|---:|---:|
| pinned | RIPPLE | 83.9% | 94.8% | 94.2% | 94.5% | 1 |
| pinned | AnchorTrack | 96.7% | 97.6% | 97.6% | 98.1% | 0 |
| neural | RIPPLE | 59.1% | 78.5% | 79.3% | 81.7% | >12 |
| neural | AnchorTrack | 87.8% | 92.9% | 93.5% | 92.7% | 0.5 |
| freely | RIPPLE | 68.2% | 80.3% | 82.0% | 85.1% | >12 |
| freely | AnchorTrack | 81.8% | 91.3% | 93.1% | 95.4% | 0.5 |
| sperm | RIPPLE | 3.4% | 9.6% | 13.5% | 19.5% | >12 |
| sperm | AnchorTrack | 7.4% | 42.2% | 54.8% | 77.6% | >12 |

Mean solve time per update (s): pinned: RIPPLE 0.008 / AnchorTrack 0.31, neural: RIPPLE 0.008 / AnchorTrack 0.33, freely: RIPPLE 0.008 / AnchorTrack 0.32, sperm: RIPPLE 0.008 / AnchorTrack 1.08
