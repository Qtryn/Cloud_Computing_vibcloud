# VibCloud development

- Use Python 3.11 or 3.12 for core work and keep Windows and Linux commands compatible. Use an isolated environment for TensorFlow.
- Start with `python -m vibcloud.cli doctor`, `python -m vibcloud.cli test`, and `python -m vibcloud.cli demo offline`. Consult [project status](docs/PROJECT_STATUS.md) for the last verified gates.
- Keep the `axis33-v1` feature ordering, units, 500-sample window, and FFT bands consistent between C++ and Python. Version a semantic change and rerun parity.
- Preserve deployment safeguards, including loopback-only demo ports and explicit Kubernetes context. Get operator authorization before hardware writes, destructive operations, paid deployment, or Git pushes.
- Keep secrets, raw recordings, model candidates, virtual environments, and build caches out of Git. Treat generated or simulated evidence as such. Record the command, environment and artifact for each verified gate.
- Review real sessions before any training or promotion. Keep splits independent by recording session and reserve final holdout for evaluation.
