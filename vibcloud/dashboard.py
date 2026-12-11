"""Hardware-free interactive demo UI.

Runs the real signal -> axis33-v1 features -> PCA detector code for N virtual devices,
and a *modelled* MQTT -> Kafka -> processor pipeline with fixed/HPA/KEDA scaling.
Everything shown is SIMULATED evidence, not a hardware or cluster benchmark.
"""
import argparse
import collections
import json
import math
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

from .contracts import encode, make
from .core import FAULTS, Detector, features, signal
from .simulator import reference_model

MODEL_VERSION = "pca-sim-v1"
HISTORY = 120
MAX_DEVICES = 100
PARTITIONS = 12          # max useful consumers for one consumer group
POD_STARTUP_TICKS = 4    # simulated pod cold start
DOWNSCALE_WINDOW = 30    # compressed scale-down stabilization (HPA default is 300 s)
KEDA_COOLDOWN = 15       # compressed KEDA cooldownPeriod before 1 -> 0 (default 300 s)
HTML = Path(__file__).with_name("dashboard.html")


class Device:
    def __init__(self, idx, threshold):
        self.id = f"sim-{idx:03}"
        self.rng = np.random.default_rng(1000 + idx)
        self.det = Detector(threshold)
        self.fault, self.remaining, self.forced = "normal", 0, ""
        self.n, self.score, self.anomaly = 0, 0.0, False
        self.scores = collections.deque(maxlen=60)
        self.x = self.f = None


class Sim:
    def __init__(self):
        self.model = reference_model()
        self.lock = threading.Lock()
        self.cfg = dict(devices=10, mode="edge", scaling="keda", prob=0.005, capacity=12,
                        fixed=2, speed=1, paused=False, selected="sim-000")
        self.reset()

    def reset(self):
        self.tick = 0
        self.devices = []
        self.queue = collections.deque()
        self.pods = [0]            # ticks until ready; 0 = ready
        self.desired = 1
        self.recommend = collections.deque(maxlen=DOWNSCALE_WINDOW)
        self.idle = 0
        self.sizes = {}            # kind -> [count, mean bytes]
        self.series = {k: collections.deque(maxlen=HISTORY)
                       for k in ("lag", "ready", "pods", "in_rate", "out_rate", "bytes", "raw_bytes", "wait")}
        self.alerts = collections.deque(maxlen=40)
        self.totals = dict(windows=0, messages=0, bytes=0, raw_bytes=0, alerts=0)
        self.last = {}
        self.resize(self.cfg["devices"])

    def resize(self, n):
        n = max(1, min(MAX_DEVICES, int(n)))
        while len(self.devices) < n:
            self.devices.append(Device(len(self.devices), self.model.threshold))
        del self.devices[n:]
        self.cfg["devices"] = n
        if self.cfg["selected"] not in {d.id for d in self.devices}:
            self.cfg["selected"] = self.devices[0].id

    def payload_size(self, d, kind):
        count, mean = self.sizes.get(kind, (0, 0.0))
        if count < 20:  # measure real serialized messages, then reuse the running mean
            msg = make(d.id, kind, d.f, d.score, MODEL_VERSION, None if kind == "heartbeat" else d.x,
                       source="synthetic", scenario=d.fault, threshold=self.model.threshold, window_seq=d.n)
            count, mean = count + 1, mean + (len(encode(msg)) - mean) / (count + 1)
            self.sizes[kind] = (count, mean)
        return mean

    def step(self):
        c, t = self.cfg, self.tick + 1
        self.tick = t
        produced = nbytes = raw_bytes = 0
        for d in self.devices:
            if d.remaining == 0:
                d.fault = d.forced or (str(d.rng.choice(FAULTS)) if d.rng.random() < c["prob"] else "normal")
                d.remaining = 6 if d.fault != "normal" else 1
            d.remaining -= 1
            d.n += 1
            d.x = signal(d.rng, d.fault)
            d.f = features(d.x)
            d.score = float(self.model.score(d.f))
            d.anomaly = d.det.update(d.score)
            d.scores.append(d.score)
            if c["mode"] == "raw":
                kinds = ["raw"]
            else:
                kinds = (["event"] if d.anomaly else []) + (["heartbeat"] if d.n == 1 or d.n % 30 == 0 else [])
            for k in kinds:
                nbytes += self.payload_size(d, k)
                self.queue.append((t, k, d.id, d.fault, d.score, d.anomaly and k != "heartbeat"))
                produced += 1
            raw_bytes += self.payload_size(d, "raw")

        lag_before = len(self.queue)
        ready = sum(p == 0 for p in self.pods)
        budget, done, waits = ready * c["capacity"], 0, []
        while self.queue and done < budget:
            t0, kind, dev, scenario, score, alert = self.queue.popleft()
            done += 1
            waits.append(t - t0)
            if alert:
                self.alert(dev, scenario, score, t - t0)
        util = done / budget if budget else 0.0
        self.pods = [max(0, p - 1) for p in self.pods]
        self.autoscale(lag_before, util, ready)

        lag = len(self.queue)
        wait = (sum(waits) / len(waits)) if waits else (self.series["wait"][-1] if self.series["wait"] else 0)
        for k, v in (("lag", lag), ("ready", sum(p == 0 for p in self.pods)), ("pods", len(self.pods)),
                     ("in_rate", produced), ("out_rate", done), ("bytes", nbytes), ("raw_bytes", raw_bytes),
                     ("wait", wait)):
            self.series[k].append(round(v, 2))
        self.totals["windows"] += len(self.devices)
        self.totals["messages"] += produced
        self.totals["bytes"] += nbytes
        self.totals["raw_bytes"] += raw_bytes
        self.last = dict(util=round(util, 3), desired=self.desired)

    def autoscale(self, lag, util, ready):
        c, t, cap = self.cfg, self.tick, PARTITIONS
        cur = len(self.pods)
        if c["scaling"] == "fixed":
            target = max(1, min(cap, int(c["fixed"])))
        else:
            if c["scaling"] == "hpa":
                period = 5
                # CPU-style target 70 %: blind to backlog, saturates at 100 % utilisation.
                want = max(1, min(cap, math.ceil(ready * util / 0.7))) if ready else max(1, cur)
            else:
                period = 3
                # KEDA Kafka scaler: replicas = ceil(lag / lagThreshold); zero only after an idle cooldown.
                self.idle = self.idle + 1 if lag == 0 else 0
                want = min(cap, math.ceil(lag / max(1, c["capacity"])))
                if want == 0 and self.idle < KEDA_COOLDOWN:
                    want = 1 if cur else 0
                if cur == 0 and lag > 0:
                    want, period = max(want, 1), 1  # activation from zero
            if t % period:
                return
            self.recommend.append(want)
            # scale up immediately; scale down only to the highest recent recommendation
            if want == 0:
                target = 0  # KEDA cooldownPeriod already elapsed; 1 -> 0 bypasses the HPA window
            else:
                target = want if want >= cur else min(cur, max(list(self.recommend)[-DOWNSCALE_WINDOW // period:]))
        self.desired = target
        if target > cur:
            self.pods += [POD_STARTUP_TICKS] * (target - cur)
        elif target < cur:
            self.pods.sort()          # remove starting pods first
            self.pods = self.pods[:target]
            self.pods.reverse()

    def alert(self, dev, scenario, score, wait):
        self.totals["alerts"] += 1
        if self.alerts and self.alerts[0]["device"] == dev and self.tick - self.alerts[0]["last_tick"] <= 10:
            a = self.alerts[0]
            a.update(count=a["count"] + 1, last_tick=self.tick, score=round(max(a["score"], score), 2))
            return
        self.alerts.appendleft(dict(device=dev, scenario=scenario, score=round(score, 2), wait=wait,
                                    tick=self.tick, last_tick=self.tick, count=1,
                                    time=time.strftime("%H:%M:%S")))

    def control(self, body):
        c = self.cfg
        if body.get("reset"):
            self.reset()
        if "devices" in body:
            self.resize(body["devices"])
        for key, choices in (("mode", ("edge", "raw")), ("scaling", ("fixed", "hpa", "keda"))):
            if body.get(key) in choices:
                c[key] = body[key]
                self.recommend.clear()
        for key, lo, hi in (("prob", 0, 0.5), ("capacity", 1, 100), ("fixed", 1, PARTITIONS), ("speed", 1, 10)):
            if key in body:
                c[key] = min(hi, max(lo, float(body[key]) if key == "prob" else int(body[key])))
        if "paused" in body:
            c["paused"] = bool(body["paused"])
        if body.get("selected") in {d.id for d in self.devices}:
            c["selected"] = body["selected"]
        if "inject" in body:
            fault = body["inject"].get("fault", "")
            if fault and fault not in FAULTS:
                raise ValueError("unknown fault")
            for d in self.devices:
                if d.id == body["inject"].get("device", c["selected"]):
                    d.forced, d.remaining = fault, 0
        if "storm" in body:  # inject one fault on a fraction of the fleet
            for d in self.devices:
                d.forced, d.remaining = (str(d.rng.choice(FAULTS)) if body["storm"] and d.rng.random() < .3 else ""), 0

    def snapshot(self):
        th = self.model.threshold
        sel = next(d for d in self.devices if d.id == self.cfg["selected"])
        detail = None
        if sel.x is not None:
            f = sel.f.reshape(3, 11)
            detail = dict(id=sel.id, fault=sel.fault, forced=sel.forced, score=sel.score, anomaly=sel.anomaly,
                          wave=np.round(sel.x[::2].T, 3).tolist(), scores=[round(s, 3) for s in sel.scores],
                          rms=np.round(f[:, 0], 4).tolist(), peak=np.round(f[:, 1], 4).tolist(),
                          crest=np.round(f[:, 2], 2).tolist(), bands=np.round(f[:, 3:], 6).tolist())
        return dict(tick=self.tick, cfg=self.cfg, threshold=th, faults=FAULTS, partitions=PARTITIONS,
                    devices=[dict(id=d.id, score=round(d.score, 2), anomaly=d.anomaly, fault=d.fault, forced=d.forced)
                             for d in self.devices],
                    detail=detail, series={k: list(v) for k, v in self.series.items()},
                    pods=self.pods, lag=len(self.queue), last=self.last, totals=self.totals,
                    sizes={k: round(v[1]) for k, v in self.sizes.items()}, alerts=list(self.alerts))

    def run(self):
        while True:
            with self.lock:
                c = self.cfg
                if not c["paused"]:
                    self.step()
                delay = 1 / c["speed"]
            time.sleep(delay)


def make_handler(sim):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self.send(200, HTML.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/state":
                with sim.lock:
                    self.send(200, sim.snapshot())
            else:
                self.send(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/api/control":
                return self.send(404, {"error": "not found"})
            try:
                length = min(int(self.headers.get("Content-Length", 0)), 10_000)
                body = json.loads(self.rfile.read(length) or b"{}")
                with sim.lock:
                    sim.control(body)
                self.send(200, {"ok": True})
            except (ValueError, TypeError, AttributeError) as error:
                self.send(400, {"error": str(error)})
    return Handler


def serve(port=8050, open_browser=True):
    sim = Sim()
    threading.Thread(target=sim.run, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(sim))  # loopback only
    url = f"http://127.0.0.1:{port}/"
    print(f"VibCloud simulated dashboard: {url}  (Ctrl-C to stop)", flush=True)
    if open_browser:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8050)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    return serve(args.port, not args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
