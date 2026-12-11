# VibCloud report source
Build with `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex` (or run pdflatex three times). The HCMUT logo was extracted from the supplied sample report. `data/autoscaling_summary.csv` and individual traces are outputs of the included Python queue simulation (numpy + matplotlib), not Kubernetes runtime measurements. `data/starter_payload.csv` comes from the supplied Starter archive. Later team-reported results are not independently auditable in the supplied archives; see report section on evidence. Update title page with confirmed full team roster before submission.

## Final revision
Course and student details taken from the supplied 25-slide CO3143 seminar. Added AWS deployment mapping, capacity analysis, 36 sensitivity runs, and six fixed-capacity control runs.

```bash
python scripts/sensitivity.py
python scripts/fixed_capacity.py
latexmk -pdf -interaction=nonstopmode main.tex
```
The sensitivity study is a discrete-time model, not measured Kubernetes execution. The December 11 team-reported metrics are attributed to their source; the later repository/logs were not provided in the available archives.

## Submission reference update
The three internal proposal/starter/seminar bibliography entries were removed. The project source repository is linked in the report, and archived December results are referenced at commit `1faf88eeb0ec427b45532b7897d4c9034d42dd53`. Simulation results and diagrams are unchanged. The recorded runtime evidence was inspected in GitHub, not rerun in this revision.
