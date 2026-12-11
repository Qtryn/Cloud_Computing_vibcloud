"""Simulated dashboard model: detection, edge bandwidth saving and scaling behaviour."""
from vibcloud.dashboard import Sim


def run(sim, ticks):
    for _ in range(ticks):
        sim.step()


def test_injected_fault_raises_alert():
    sim = Sim()
    sim.control({"prob": 0, "inject": {"device": "sim-000", "fault": "bearing"}})
    run(sim, 6)
    assert any(a["device"] == "sim-000" for a in sim.alerts)
    assert sim.snapshot()["detail"]["anomaly"]


def test_edge_mode_uses_less_bandwidth_than_raw():
    sim = Sim()
    sim.control({"prob": 0})
    run(sim, 30)
    assert sim.totals["bytes"] < 0.1 * sim.totals["raw_bytes"]


def test_keda_drains_raw_backlog_and_fixed_does_not():
    lags = {}
    for scaling in ("fixed", "keda"):
        sim = Sim()
        sim.control({"prob": 0, "devices": 100, "mode": "raw", "scaling": scaling})
        run(sim, 60)
        lags[scaling] = len(sim.queue)
    assert lags["keda"] < 50 < lags["fixed"]


def test_keda_scales_to_zero_when_idle():
    sim = Sim()
    sim.control({"prob": 0, "devices": 1, "scaling": "keda"})
    run(sim, 29)  # first heartbeat only, then idle until the next heartbeat at window 30
    assert len(sim.pods) == 0
