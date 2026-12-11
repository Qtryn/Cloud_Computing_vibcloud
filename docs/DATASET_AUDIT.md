# Colab dataset audit — 2026-12-11

## Retained synthetic corpus used for delivery

The available local corpus is the earlier `scripts.synthetic_dataset` output retained with its original model bundle. Both were copied to the Git-ignored `data/synthetic-demo/` and `models/synthetic-demo/` directories, preserving their bytes. This corpus is the verified experiment input for the final report. There are six sessions, 92 windows, 46,000 three-axis sample instants at the 500 Hz grid, and 3,401,875 recording CSV bytes. There are 68 normal, 12 imbalance and 12 misalignment windows. The canonical validation gate passed and no exact duplicate window appeared across splits. Generation seeds run from 0 through 5. The base rotation remains 20 Hz across splits, so exact non-duplication alone provides no evidence of generalization across operating speeds. Looseness, bearing impacts and spikes are available simulator scenarios outside this particular corpus.

The measured inventory is in `data/manifest.csv` and `data/dataset_summary.json`. The [report](../reports/final/FINAL_REPORT.md) provides the plots, provenance distinctions and measured cloud results.

## Colab retrieval status

**Status: blocked at source retrieval.** The confirmed GitHub refs are `origin/main` and `origin/thang`. The latest `thang` commit adds a dashboard simulation. Its tree contains no Colab notebook, raw or feature dataset, or model bundle. See [Git synchronization](GIT_SYNC_REPORT.md).

An additional metadata search of the connected Google Drive for `VibCloud` and `Cloud_Computing_vibcloud` returned zero matches. The Colab notebook URL, artifact path or commit SHA remains the missing input.

| Artifact inspected | Content and provenance |
| --- | --- |
| `results/2026-12-05/offline/offline_payload.csv` | 12 aggregate rows from the existing synthetic payload experiment. Columns are `scenario`, `mode`, `windows`, `events`, `messages`, and `payload_bytes`. Six scenarios were exercised in edge and raw modes, with 60 simulated windows in each row. |
| `results/2026-12-05/ml-synthetic-manifest.json` | The previous host model report explicitly declares `dataset_kind=synthetic`. Its metrics describe the synthetic qualification run. |

Git has zero identifiable Colab recording files in these refs. The number of Colab recordings, devices, sessions, and classes is unknown. The two inspected reports do not contain raw acceleration timestamps, so sampling rate, jitter, missing samples, genuine class balance, and train/test overlap remain unmeasured for the Colab dataset. There is no signal currently suitable for data-derived figures from the Colab workflow.

The [inventory](../results/2026-12-11/dataset-inventory/dataset_summary.json) records the files actually inspected. When the dataset is located, keep the original files read-only and write audit artifacts to a fresh output directory. `scripts.audit_dataset` records SHA-256, flags LFS pointers, inspects CSV contents and reads NumPy array headers without loading their contents. It computes within-window timing only for a recognized VibCloud capture schema. For an unfamiliar format, first inspect the Colab notebook, axis definitions and timestamps, then document any conversion into the existing contract. `scripts.validate_dataset` applies the same review and split rules as `ml.prepare`.
