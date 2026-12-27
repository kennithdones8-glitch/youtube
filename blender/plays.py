"""Basketball that is really played: where both players and the ball are at every moment, and a camera at the side of the court that follows them.

A play moves people over the floor, so it takes the place of their marks and their acts. Everybody else stands at the side line or sits in the stands.
The hoop hangs over (0, 2.16); players come from the front of the room (small y) and are seen from the side, turned a little towards the lens.
"""
import math

from mathutils import Matrix, Vector

import people
import studio as st

HOOP = Vector((0, 2.16, 3.02))
SIDE = math.radians(90)  # the way to the lens
KINDS = ("drive", "three", "far", "miss", "cross", "dunk")
RACES = ("race", "lead", "drop", "back", "steal")  # two people and a finish line, no ball
LINE = .9  # where it lies on the floor
TAU = 2 * math.pi


def _k(t, a, b):
    return st.smooth(max(0, min(1, (t - a) / max(.01, b - a))))


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def _run(t, v=1.0):  # legs and a loose left arm, for somebody on the move
    w = t * 13 * v
    s = math.sin(w)
    return {"walk": w, "handL": (.36, -.16 + .22 * s, .16), "chest": (.18, 0, .08 * s), "head": (-.10, 0, 0), "squat": .09, "stance": .04}


def _guard(t, v=1.0):  # low, wide, on the toes, hands in the way
    s, c = math.sin(t * 11 * v), math.sin(t * 7.3 + 1)
    return {"walk": t * 11 * v, "handR": (.66, -.34, .50 + .09 * c), "handL": (.62, -.38, .36 - .09 * c), "squat": .20, "stance": .13, "chest": (.20, 0, .06 * s), "head": (-.12, 0, 0), "sway": .04 * c, "palmR": (0, -.7, .5), "palmL": (0, -.7, .5)}


def _dribble(t):
    k = abs(math.cos(t * 9.4))
    return {"handR": (.40, -.42, -.06 + .18 * k), "palmR": (0, 0, -.5)}


class Play:
    def __init__(self, kind, by, on, size, dur, seed=1):
        self.kind, self.by, self.on, self.s, self.d = kind, by, on, size, max(.9, dur)
        self.a, self.b = size[by], size.get(on, 1)
        self.k = min(1, self.d / 2.5)  # a short cut plays the same thing a little quicker
        self.go = {"three": .85, "miss": .85, "far": .75, "cross": 9e9, "drive": 9e9, "dunk": 9e9}[kind] * self.k  # the ball leaves the hand
        self.y0 = {"three": -1.35, "miss": -1.35, "far": -4.4, "drive": -2.5, "cross": -1.5, "dunk": -2.7}[kind]
        p0 = self.hand(self.go) if self.go < 99 else None
        if p0:
            goal = HOOP + (Vector((.06, -.30, .06)) if kind == "miss" else Vector())
            self.p0, self.goal, self.fly = p0, goal, (.50 + .11 * (goal - p0).length) * max(.8, self.k)

    # ---- where people are: x, y, height over the floor, which way they face
    def way(self, who, t):
        k, y0 = self.k, self.y0
        turn, back = math.radians(148), math.radians(34)
        if who == self.by:
            if self.kind == "drive":
                u = min(1, t / self.d)
                return .18 * math.sin(t * 3.1), y0 + 2.5 * u ** .9, 0, turn + .22 * math.cos(t * 3.1)
            if self.kind in ("three", "far", "miss"):
                u = _k(t, 0, .40 * k)
                return .05, y0 - .30 * (1 - u) * (self.kind != "far"), 0, turn
            if self.kind == "cross":
                a, b = _k(t, .15 * k, .55 * k), _k(t, .60 * k, 1.55 * k)
                return .45 * math.sin(math.pi * min(1, b * 1.05)) - .22 * math.sin(math.pi * a), y0 + .45 * a + 2.25 * b, 0, turn - .25 * math.sin(math.pi * b)
            u, j = _k(t, 0, .95 * k), max(0, min(1, (t - .72 * k) / (.95 * k)))
            return .04, y0 + 4.15 * u, self.top() * math.sin(math.pi * min(1, j * .98)) ** .8, turn
        if self.kind == "drive":
            x, y, _, _ = self.way(self.by, max(0, t - .14))
            return x * 1.25, y + 1.12, 0, back + .15 * math.sin(t * 4)
        if self.kind in ("three", "miss"):
            u = _k(t, .35 * k, .80 * k)
            return -.05, y0 + 1.55 - .50 * u, 0, back
        if self.kind == "far":
            return -.05, y0 + 1.5 - .3 * _k(t, .3 * k, .8 * k), 0, back
        if self.kind == "cross":
            return -.10 - .30 * _k(t, .2 * k, .5 * k), y0 + 1.45, 0, back + 1.2 * _k(t, .75 * k, 1.05 * k)
        return .78 * _k(t, .2 * k, .5 * k), -.1, 0, back + 1.35 * _k(t, .5 * k, .95 * k)  # jumps out of the way and turns to look

    def top(self):
        return max(.35, 3.16 - 2.28 * self.a)

    def pose(self, who, t):
        k = self.k
        if who == self.by:
            if self.kind == "drive":
                return {**_run(t, .8), **_dribble(t)}
            if self.kind in ("three", "far", "miss"):
                a, up = _k(t, .30 * k, .55 * k), _k(t, self.go - .24 * k, self.go)
                j = max(0, math.sin(math.pi * max(0, min(1, (t - self.go + .22 * k) / (.56 * k)))))
                low = {**_dribble(t), "handL": (.40, -.30, .16)}
                return {"handR": _mix(_mix(low["handR"], (.14, -.42, .26), a), (.20, -.44, 1.22), up), "handL": _mix(_mix(low["handL"], (.14, -.42, .26), a), (.28, -.36, .92), up), "squat": .10 + .14 * a * (1 - up) - .10 * up, "jump": .30 * j, "chest": (.12 * (1 - up) - .05 * up, 0, 0), "head": (-.10 - .08 * up, 0, 0), "stance": .05}
            if self.kind == "cross":
                return {**_run(t, 1.1), **_dribble(t)}
            up, slam, land = _k(t, .62 * k, .90 * k), _k(t, 1.02 * k, 1.16 * k), _k(t, 1.5 * k, 1.7 * k)
            run = _run(t)
            if up > .05:
                run["walk"] = 0
            return {**run, "handR": _mix(_mix(_dribble(t)["handR"], (.24, -.34, 1.30), up), (.20, -.74, .70), slam), "handL": _mix(run["handL"], (.60, -.05, .90), up * (1 - .4 * land)), "chest": (.18 - .30 * up + .35 * slam * (1 - land), 0, 0)}
        if self.kind == "drive":
            return _guard(t)
        if self.kind in ("three", "miss", "far"):
            up = _k(t, .62 * k, .84 * k)
            j = max(0, math.sin(math.pi * max(0, min(1, (t - .66 * k) / (.62 * k)))))
            g = _guard(t)
            if up > .1:
                g["walk"] = 0
            return {**g, "handR": _mix(g["handR"], (.26, -.36, 1.28), up), "squat": .20 * (1 - up), "jump": .36 * j, "head": (-.16 * up, 0, 0)}
        if self.kind == "cross":
            g, f = _guard(t, .8), max(0, min(1, (t - .80 * k) / (.45 * k))) ** 1.8
            hop = .09 * math.exp(-((t - 1.38 * k) / .09) ** 2)
            fl = math.sin(t * 24) * (1 - f)
            if f > .02:
                g["walk"] = 0
            return {**g, "tilt": -1.50 * f + hop, "jump": .20 * f + hop, "handR": _mix(g["handR"], (.60, -.12, .80 + .2 * fl), min(1, f * 3)), "handL": _mix(g["handL"], (.60, -.12, .80 - .2 * fl), min(1, f * 3)), "squat": .20 * (1 - f), "wide": 1}
        return {"handR": (.36, -.20, .30), "handL": (.36, -.20, .30), "squat": .05, "wide": 1, "head": (-.14 * _k(t, .6 * k, k), 0, 0)}

    # ---- the ball
    def local(self, t, x, y, z):
        px, py, pz, yaw = self.way(self.by, t)
        return Vector((px, py, pz + self.pose(self.by, t).get("jump", 0))) + Matrix.Rotation(yaw, 3, "Z") @ (Vector((x, y, z)) * self.a)

    def hand(self, t):
        """The ball while somebody has it: bounced by the right hand, or held in both."""
        k, Q = self.k, self.pose(self.by, t)
        h = abs(math.cos(t * 9.4))
        low = self.local(t, -.42, -.54, 0)
        low.z = .19 + (people.HIP * self.a * .90 - .19) * h ** .7
        r = Q["handR"]
        held = self.local(t, -r[0] * .55, r[1] - .10, people.HIP + .06 + r[2] + (.12 if r[2] > .8 else .05))
        if self.kind == "dunk":
            return low.lerp(held, _k(t, .50 * k, .66 * k))
        if self.kind in ("three", "far", "miss"):
            return low.lerp(held, _k(t, .30 * k, .46 * k))
        return low

    def ball(self, t):
        k = self.k
        if self.kind == "cross":  # through the legs, off the floor, and into the hand again
            a, b = .62 * k, 1.12 * k
            if a <= t < b:
                u = (t - a) / (b - a)
                foe = self.way(self.on, t)
                p, q = self.hand(a), self.hand(b)
                m = Vector((foe[0], foe[1], .19))
                v = p.lerp(m, u * 2) if u < .5 else m.lerp(q, u * 2 - 1)
                v.z += .16 * math.sin(math.pi * ((u * 2) % 1))
                return v
            return self.hand(t)
        if self.kind == "dunk":
            a = 1.12 * k
            if t < a:
                return self.hand(t).lerp(HOOP + Vector((0, -.05, .22)), _k(t, .92 * k, 1.08 * k))
            return self.drop(t - a, HOOP + Vector((0, 0, .1)), 3.2)
        if t < self.go:
            return self.hand(t)
        u = (t - self.go) / self.fly
        if u < 1:
            v = self.p0.lerp(self.goal, u)
            v.z += (.9 + .16 * (self.goal - self.p0).length) * 4 * u * (1 - u)
            return v
        if self.kind == "miss":  # off the rim and back over everybody's heads
            w = t - self.go - self.fly
            z = self.goal.z + 2.0 * w - 4.9 * w * w
            return Vector((self.goal.x + .5 * w, self.goal.y - 1.9 * w, z if z > .19 else .19 + abs(math.sin((w - 1) * 6)) * .5 * math.exp(-(w - 1))))
        return self.drop(t - self.go - self.fly, HOOP, 1.0)

    def drop(self, w, p, v):
        z = p.z - v * w - 4.9 * w * w
        land = (-v + math.sqrt(v * v + 19.6 * (p.z - .19))) / 9.8
        if w > land:
            z = .19 + abs(math.sin((w - land) * 6.5)) * .8 * math.exp(-(w - land) * 1.2)
        return Vector((p.x, p.y - .25 * max(0, w - land), z))

    # ---- the lens
    def camera(self, t):
        """Where to look, and how much of the court fits across the picture."""
        a, b = self.way(self.by, t), self.way(self.on, t)
        mid, h = (a[1] + b[1]) / 2, 1.50
        k = self.k
        if self.kind == "drive":
            return mid + .15, h, 2.9
        if self.kind == "cross":
            u = _k(t, .75 * k, 1.4 * k)
            return mid - .1 + .25 * u, h - .10, 3.0
        if self.kind in ("three", "miss"):
            u = _k(t, self.go - .25 * k, self.go + .5 * self.fly)
            return mid + (.42 - mid) * u, h + .42 * u, 3.0 + 1.45 * u
        if self.kind == "dunk":
            u = _k(t, .35 * k, .95 * k)
            return mid + .2 + (1.15 - mid - .2) * u, h + .55 * u, 3.1 + .3 * u
        u = _k(t, self.go, self.go + .92 * self.fly)  # from very far away: the picture goes with the ball
        return mid + (1.45 - mid) * u, h + .95 * u + .7 * math.sin(math.pi * u), 3.0 + .3 * u


class Race:
    """A race that somebody (by) runs and somebody else (on) mostly does not."""
    go, ball = 9e9, None

    def __init__(self, kind, by, on, size, dur, seed=1):
        self.kind, self.by, self.on, self.d = kind, by, on, max(.9, dur)

    def way(self, who, t):
        u, turn, back = min(1, t / self.d), math.radians(140), math.radians(34)
        if self.kind == "race":  # off they go, one of them faster than the other
            return (.35, -5.6 + 5.0 * u, 0, turn) if who == self.by else (-.55, -5.6 + .62 * min(t, 4) + .06 * t, 0, turn - .2)
        if self.kind == "lead":  # one of them almost there, nobody behind him
            return (.35, -3.8 + 2.8 * u, 0, turn) if who == self.by else (-.55, -7.2 + 2.6 * u, 0, turn - .2)
        if self.kind == "drop":  # nearly there, and then a noise behind him
            if who == self.by:
                k = _k(t, .55, .95)
                return .35, -1.0 + 1.1 * _k(t, 0, .8), 0, turn + (back - turn) * k
            return -.1, -2.45 + .35 * _k(t, 0, .5), 0, turn - .65 * _k(t, .15, .55)
        if self.kind == "back":
            if who == self.by:
                k = _k(t, 0, min(1.3, self.d * .7))
                return .15 - .55 * k, .1 - 1.55 * k, 0, back
            return -.1, -2.1, 0, turn - .65
        if who == self.by:  # still down on one knee, watching it happen
            return -.45, -1.45, 0, back + (turn - back) * _k(t, .75, 1.25)
        k = max(0, min(1, (t - .75) / max(1.2, self.d - .95)))
        return -.1 + .45 * min(1, k * 3), -2.1 + 3.55 * k, 0, turn - .65 * (1 - _k(t, .3, .8))

    def pose(self, who, t):
        s = math.sin(t * 9)
        down = {"tilt": -1.50, "jump": .20, "handR": (.30, -.40, .06), "handL": (.62, -.05, .40), "head": (-.12, 0, .16 * math.sin(t * 5))}
        stroll = {"walk": t * 6.2, "handR": (.36, -.05 - .12 * math.sin(t * 6.2), -.12), "handL": (.36, -.05 + .12 * math.sin(t * 6.2), -.12), "chest": (-.05, 0, 0)}
        sprint = {"walk": t * 15, "handR": (.34, -.22 - .22 * math.sin(t * 15), .22), "handL": (.34, -.22 + .22 * math.sin(t * 15), .22), "chest": (.24, 0, .10 * math.sin(t * 15)), "head": (-.14, 0, 0), "squat": .07}
        if self.kind == "race":
            return sprint if who == self.by else stroll
        if self.kind == "lead":
            c = math.sin(t * 11)
            return {**sprint, "walk": t * 11, "handR": (.34, -.22 - .22 * c, .22), "handL": (.34, -.22 + .22 * c, .22), "chest": (.24, 0, .10 * c)} if who == self.by else stroll
        if self.kind == "drop":
            if who == self.by:
                k = _k(t, .6, .9)
                return {**sprint, "walk": t * 15 if t < .75 else 0, "handR": _mix(sprint["handR"], (.36, -.10, -.10), k), "handL": _mix(sprint["handL"], (.36, -.10, -.10), k), "chest": (.24 * (1 - k), 0, 0), "wide": t > .7}
            f = max(0, min(1, (t - .35) / .45)) ** 1.8
            return {**down, "walk": t * 6.2 if f < .02 else 0, "tilt": -1.50 * f, "jump": .20 * f, "handR": _mix((.36, -.1, -.1), down["handR"], f), "handL": _mix((.36, -.1, -.1), down["handL"], f)}
        if self.kind == "back":
            if who == self.on:
                return down
            k = _k(t, min(1.1, self.d * .6), min(1.5, self.d * .85))
            return {**sprint, "walk": t * 15 if k < .1 else 0, "squat": .07 + .36 * k, "handR": _mix(sprint["handR"], (.30, -.52, .10), k), "handL": _mix(sprint["handL"], (.30, -.40, .30), k), "wide": 1}
        if who == self.by:
            k = _k(t, .9, 1.5)
            return {"squat": .43 * (1 - k), "handR": _mix((.30, -.52, .10), (.62, -.20, .34), k), "handL": _mix((.30, -.40, .30), (.62, -.20, .34), k), "wide": 1, "walk": 0, "head": (-.05, 0, 0)}
        f = 1 - _k(t, .1, .72)
        return {**stroll, "walk": t * 6.2 if f < .02 else 0, "tilt": -1.50 * f, "jump": .20 * f, "handR": _mix(stroll["handR"], down["handR"], f), "handL": _mix(stroll["handL"], down["handL"], f)}

    def camera(self, t):
        a, b = self.way(self.by, t)[1], self.way(self.on, t)[1]
        if self.kind == "race":
            gap = abs(a - b)
            return (a + b) / 2 + .1, 1.45 + .10 * max(0, gap - 2), max(2.9, min(5.0, gap + 1.8))
        if self.kind == "lead":  # on the leader, and the finish line coming into the picture
            return self.way(self.by, t)[1] + .25 + .5 * min(1, t / self.d), 1.3, 3.9
        if self.kind == "drop":
            return -1.0, 1.35, 4.2
        if self.kind == "back":
            return (a + b) / 2 - .1, 1.25, max(2.9, abs(a - b) + 1.9)
        return max(-1.6, (a + b) / 2 + .1), 1.35, max(3.0, abs(a - b) + 1.7)


def play(kind, *a, **k):
    return (Race if kind in RACES else Play)(kind, *a, **k)
