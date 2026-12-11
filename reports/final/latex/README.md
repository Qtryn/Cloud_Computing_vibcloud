# CO3143 submission report

[Final PDF](VibCloud_CO3143_Final_Submission.pdf) · [LaTeX source](main.tex) · [Report-to-code traceability](../../../docs/REPORT_TRACEABILITY.md)

The supplied PDF has 34 pages. The title page, figures, analysis and team roster come from the supplied submission package. The [December eight-page report](../FINAL_REPORT.md) is an earlier verification snapshot.

## Build

From this directory, with TeX Live including Latin Modern, Vietnamese T5 font support, and the required TikZ and LaTeX packages, run:

```sh
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

This creates `main.pdf`. The submitted vector figures are in [figures](figures), and the Starter evidence cited in the report is in [data](data). The [autoscaling module](../../../experiments/autoscaling/README.md) holds the original simulation CSVs and the current commands to reproduce them. Use the [repository setup](../../../README.md) for the current code and demo commands. The report distinguishes prior Starter observations, local Compose and host measurements, queue simulation, and the Kubernetes/EKS deployment design.
