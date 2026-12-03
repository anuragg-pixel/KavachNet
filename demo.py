import os
from datetime import datetime, timedelta

import joblib
import numpy as np

from adaptive import RiskEngine, WOMAN, CHILD
from features import build_matrix
from hub import Hub, Server
from security import DeviceChannel, Verifier, ReplayError, TamperError
from simulator import make_window

MASTER = b"demo-master-secret-change-in-deployment"
MODEL_PATH = "activity_model.joblib"


def load_model():
    if not os.path.exists(MODEL_PATH):
        import train
        train.main()
    return joblib.load(MODEL_PATH)


def run_scenario(name, device_id, profile, route, zones, steps, start, model, rng):
    verifier = Verifier(MASTER, [device_id])
    server = Server(verifier)
    sms_log = []
    channel = DeviceChannel(device_id, MASTER)
    hub = Hub(channel, server, sms_log.append)
    engine = RiskEngine(profile, route, zones)

    print("=== %s (%s profile) ===" % (name, profile.name))
    last_level = "ok"
    for i, (label, lat, lon, link_up) in enumerate(steps):
        if hub.link_up != link_up:
            hub.set_link(link_up)
            print("t+%03ds  link %s" % (i * 2, "restored, buffer flushed" if link_up else "lost"))
        window = make_window(label, rng)
        probs = model.predict_proba(build_matrix([window]))[0]
        now = start + timedelta(seconds=2 * i)
        result = engine.step(probs, window["hr"], lat, lon, now.hour)
        payload = {
            "t": now.isoformat(),
            "lat": lat,
            "lon": lon,
            "event": result["event"],
            "risk": result["risk"],
            "level": result["level"],
            "fire": result["fire"],
            "why": result["reasons"],
        }
        route_state = hub.send(payload)
        if result["level"] != last_level or result["fire"]:
            print(
                "t+%03ds  %-5s event=%-8s risk=%.2f via=%s %s"
                % (i * 2, result["level"], result["event"], result["risk"], route_state, "; ".join(result["reasons"]))
            )
            last_level = result["level"]

    print("packets accepted by server: %d" % len(server.received))
    print("alerts raised: %d, sms fallbacks: %d, still buffered: %d" % (len(server.alerts), hub.sms_sent, len(hub.queue)))
    return channel, server


def security_checks(channel, server):
    print("=== security checks ===")
    good = channel.seal({"fire": False, "note": "probe"})
    server.receive(good)
    try:
        server.receive(good)
    except ReplayError as e:
        print("replayed packet rejected: %s" % e)
    forged = bytearray(channel.seal({"fire": False}))
    idx = forged.rindex(b'"c": "') + 8
    forged[idx] = ord("0") if forged[idx] != ord("0") else ord("1")
    try:
        server.receive(bytes(forged))
    except TamperError as e:
        print("tampered packet rejected: %s" % e)


def main():
    model = load_model()
    rng = np.random.default_rng(7)

    base_lat, base_lon = 23.3441, 85.3096
    zones = [(23.3462, 85.3125, 120.0, 1.0)]
    woman_steps = []
    for i in range(25):
        woman_steps.append(("walk", base_lat + 0.00008 * i, base_lon + 0.00011 * i, True))
    for i in range(25, 35):
        woman_steps.append(("walk", base_lat + 0.00008 * i, base_lon + 0.00011 * i, False))
    for i in range(35, 41):
        woman_steps.append(("struggle", 23.3462, 85.3125, False))
    for i in range(41, 46):
        woman_steps.append(("panic", 23.3462, 85.3125, True))
    channel, server = run_scenario(
        "evening walk home", "dev-w01", WOMAN, [], zones, woman_steps, datetime(2026, 12, 3, 22, 40), model, rng
    )
    security_checks(channel, server)

    route = [(base_lat + 0.0002 * k, base_lon + 0.0002 * k) for k in range(15)]
    child_steps = []
    for k in range(20):
        child_steps.append(("walk", route[min(k // 2, 14)][0], route[min(k // 2, 14)][1], True))
    for k in range(6):
        child_steps.append(("walk", base_lat + 0.0035 + 0.0003 * k, base_lon - 0.0015, True))
    for k in range(4):
        child_steps.append(("run", base_lat + 0.0053 + 0.0003 * k, base_lon - 0.0015, True))
    print()
    run_scenario(
        "school to home", "dev-c01", CHILD, route, [], child_steps, datetime(2026, 12, 3, 15, 30), model, rng
    )


if __name__ == "__main__":
    main()
