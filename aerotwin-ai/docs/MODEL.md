# Synthetic delay prediction

Train with `python ai-engine/train.py` from the project root after installing backend/requirements.txt. It regenerates datasets/simulated-waits.csv, ai-engine/surface-wait.joblib and ai-engine/evaluation.json. The distributed artifact is trained with the pinned scikit-learn version. Load only the trusted bundled or locally trained artifact.

Each seed produces a simulated operating day. Scheduled arrivals receive reproducible offsets and weather/closure conditions. While a flight waits, the generator samples the number ahead, occupied/reserved stands, taxi token, weather hold, remaining closure, elapsed wait and next known turnaround. Once taxi-in starts it attaches the observed total waiting delay to that earlier feature row. Features use information available at sampling time. Cleaning drops incomplete observations; incomplete targets are never invented.

Training uses days 0–69, validation uses 70–84 and testing uses 85–99. Entire days and their correlated observations stay together. The median baseline estimates one constant from training. Two random forests compete on validation MAE; the selected depth is 10 with 48 trees. Across 9,180 observations, 1,388 are held out for final testing.

| Held-out metric | Median baseline | Random forest |
|---|---:|---:|
| MAE in minutes | 7.58 | 1.89 |
| RMSE in minutes | 9.18 | 2.51 |

The inference endpoint reuses the same feature extractor as training. It displays model version, time, predicted total wait and the three largest changes obtained by zeroing one input at a time. Those sensitivities depend on the chosen reference and do not establish causation. Observed waiting time becomes available at taxi-in. No confidence interval has been calibrated. Wider flight volumes, new demand distributions and other dispatch policies require a new evaluation. All training and test observations come from the same fictional simulator family. These metrics describe synthetic generalization only.
