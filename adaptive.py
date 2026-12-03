import math
from dataclasses import dataclass
from simulator import CLASSES

WARN_HOLD = 3
ALERT_CALM = 6
SEVERITY = {"walk": 0.0, "run": 0.15, "fall": 0.75, "struggle": 0.9, "panic": 0.8}


def haversine(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


@dataclass
class Profile:
    name: str
    warn: float
    alert: float
    night_boost: float
    corridor_m: float
    consecutive: int


CHILD = Profile("child", warn=0.30, alert=0.50, night_boost=0.10, corridor_m=150.0, consecutive=1)
WOMAN = Profile("woman", warn=0.40, alert=0.65, night_boost=0.15, corridor_m=0.0, consecutive=2)


class Baseline:
    def __init__(self, mean=80.0, var=100.0, alpha=0.05):
        self.mean = mean
        self.var = var
        self.alpha = alpha

    def zscore(self, x):
        return (x - self.mean) / math.sqrt(self.var + 1.0)

    def update(self, x):
        diff = x - self.mean
        self.mean += self.alpha * diff
        self.var = (1 - self.alpha) * (self.var + self.alpha * diff * diff)


class RiskEngine:
    def __init__(self, profile, route=None, zones=None):
        self.profile = profile
        self.route = route or []
        self.zones = zones or []
        self.baseline = Baseline()
        self.streak = 0
        self.in_alert = False
        self.warn_hold = 0
        self.calm = 0

    def corridor_distance(self, lat, lon):
        if not self.route:
            return 0.0
        return min(haversine(lat, lon, a, b) for a, b in self.route)

    def zone_risk(self, lat, lon):
        best = 0.0
        for z_lat, z_lon, radius, risk in self.zones:
            if haversine(lat, lon, z_lat, z_lon) <= radius:
                best = max(best, risk)
        return best

    def step(self, probs, hr, lat, lon, hour):
        event = CLASSES[int(max(range(len(probs)), key=lambda i: probs[i]))]
        base = sum(p * SEVERITY[c] for p, c in zip(probs, CLASSES))
        reasons = []
        hr_z = self.baseline.zscore(hr)
        hr_boost = 0.0
        if event != "run":
            hr_boost = 0.1 * min(max(hr_z, 0.0), 4.0)
            if hr_boost > 0.1:
                reasons.append("heart rate %.1f sd above personal baseline" % hr_z)
        ctx = 0.0
        if hour >= 22 or hour < 5:
            ctx += self.profile.night_boost
            reasons.append("night hours")
        zr = self.zone_risk(lat, lon)
        if zr > 0:
            ctx += 0.2 * zr
            reasons.append("inside flagged zone")
        if self.profile.corridor_m > 0 and self.route:
            off = self.corridor_distance(lat, lon)
            if off > self.profile.corridor_m:
                ctx += 0.35
                reasons.append("%.0f m from safe corridor" % off)
        if event in ("fall", "struggle", "panic"):
            reasons.insert(0, "model detects " + event)
        risk = min(1.0, base + hr_boost + ctx)

        fall_immediate = bool(probs[CLASSES.index("fall")] > 0.8)
        if risk >= self.profile.alert or fall_immediate:
            self.streak += 1
        else:
            self.streak = 0
        trigger_now = self.streak >= self.profile.consecutive or fall_immediate

        if risk >= self.profile.warn:
            self.warn_hold = WARN_HOLD
            self.calm = 0
        else:
            self.warn_hold = max(0, self.warn_hold - 1)
            self.calm += 1

        fire = False
        if not self.in_alert and trigger_now:
            self.in_alert = True
            fire = True
        elif self.in_alert and self.calm >= ALERT_CALM:
            self.in_alert = False

        if self.in_alert:
            level = "alert"
        elif risk >= self.profile.warn or self.warn_hold > 0:
            level = "warn"
        else:
            level = "ok"

        if level == "ok" and event == "walk":
            self.baseline.update(hr)

        return {
            "event": event,
            "risk": float(round(risk, 3)),
            "level": level,
            "fire": fire,
            "hr_z": float(round(hr_z, 2)),
            "reasons": reasons,
        }
