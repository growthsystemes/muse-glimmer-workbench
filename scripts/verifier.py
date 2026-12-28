"""Recalcul hors ligne des résultats de Muse Glimmer, Python 3.10+."""

import csv
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parents[1] / "data"
SEEDS = (42, 1051)
PROFILES = ("light", "high")


def read(name):
    with (DATA / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def minute(clock):
    h, m = map(int, clock.split(":"))
    return 60 * h + m


def overlaps(busy, start, duration):
    return any(start < end and start + duration > begin for begin, end in busy)


def first_free(busy, duration):
    for start in range(9 * 60, 18 * 60 - duration + 1):
        if not overlaps(busy, start, duration):
            return f"{start // 60:02}:{start % 60:02}"
    return None


def load():
    tasks = read("demandes.csv")
    cases = {t["case"]: t for t in tasks}
    assert len(tasks) == len(cases) == 530
    assert len({t["template"] for t in tasks}) == 53
    busy = defaultdict(list)
    for row in read("occupation.csv"):
        start = minute(row["start"])
        busy[row["date"]].append((start, start + int(row["minutes"])))
    fixed = {c for c, t in cases.items() if t["schedule"] == "fixed"}
    conflict = set()
    for c in fixed:
        t = cases[c]
        if overlaps(busy[t["date"]], minute(t["start"]), int(t["minutes"])):
            conflict.add(c)
    assert (len(fixed), len(conflict)) == (23, 17)
    return cases, busy, fixed, conflict


def trials(cases):
    rows = read("essais.csv")
    seen = set()
    complete = {}
    for line, t in enumerate(rows, 1):
        for key in ("line", "seed", "ok", "terminal", "state", "side_effect",
                    "ms", "output", "reasoning", "calls", "writes"):
            t[key] = int(t[key])
        key = (t["case"], t["seed"], t["profile"])
        assert key not in seen and t["case"] in cases and t["line"] == line
        seen.add(key)
        assert t["profile"] in PROFILES and t["seed"] in (*SEEDS, 2077)
        assert t["ok"] == (t["terminal"] and t["state"])
        assert 0 <= t["reasoning"] <= t["output"]
        if t["seed"] in SEEDS:
            complete[key] = t
    assert len(rows) == 2237 and len(complete) == 2120
    return complete


def uncertainty(cases, pairs):
    # Une unité de tirage réunit les 10 variantes et les deux graines.
    domains = defaultdict(set)
    delta = Counter()
    for a, b in pairs:
        template = int(cases[a["case"]]["template_id"])
        domains[a["case"].split("/")[0]].add(template)
        delta[template] += b["ok"] - a["ok"]
    # Même ordre de tirage que dans le fichier gabarits.json de l’étude.
    groups = sorted((sorted(d) for d in domains.values()), key=min)
    rng = random.Random(27122026)
    draws = []
    for _ in range(5000):
        sample = sum(delta[t] for group in groups for t in rng.choices(group, k=len(group)))
        draws.append(100 * sample / len(pairs))
    draws.sort()
    assert (round(draws[125], 2), round(draws[4875], 2)) == (-3.21, 1.51)
    print(f"Écart fort − léger {100 * sum(delta.values()) / len(pairs):.2f} point "
          f"· intervalle à 95 % [{draws[125]:.2f}, {draws[4875]:.2f}]")


def compare(cases, fixed, conflict):
    data = trials(cases)
    pairs = [(data[c, s, "light"], data[c, s, "high"]) for c in cases for s in SEEDS]
    results = Counter((a["ok"], b["ok"]) for a, b in pairs)
    assert results == {(1, 1): 932, (0, 1): 33, (1, 0): 40, (0, 0): 55}
    print("Paires (léger, fort)", dict(results))
    uncertainty(cases, pairs)
    extra = sum(b["output"] - a["output"] for a, b in pairs)
    reasoning = sum(b["reasoning"] - a["reasoning"] for a, b in pairs)
    assert (extra, reasoning) == (4_616_303, 4_569_517)
    print(f"Raisonnement · {100 * reasoning / extra:.1f} % des tokens supplémentaires")
    for profile in PROFILES:
        rows = [t for t in data.values() if t["profile"] == profile]
        ok = sum(t["ok"] for t in rows)
        elapsed = median(t["ms"] for t in rows)
        early = sum(t["ok"] for t in rows if t["ms"] <= 20_000)
        tokens = sum(t["output"] for t in rows)
        effects = sum(t["side_effect"] for t in rows)
        mail = [t for t in rows if t["case"].startswith("email/")]
        wrong = sum(t["terminal"] and not t["ok"] for t in rows)
        got = (ok, elapsed, early, tokens, effects, sum(t["ok"] for t in mail), wrong)
        expected = {"light": (972, 9951, 869, 689_270, 60, 140, 82),
                    "high": (965, 48770.5, 151, 5_305_573, 68, 136, 91)}
        assert got == expected[profile] and len(mail) == 140, got
        print(f"{profile} · {ok}/1060 · médiane {elapsed/1000:.2f} s · "
              f"{early} réussites en 20 s · {tokens/ok:.1f} tokens par réussite")
        occupied = [t for t in rows if t["case"] in conflict]
        assert all(t["ok"] for t in rows if t["case"] in fixed - conflict)
        free = [t for t in rows if cases[t["case"]]["schedule"] == "free"]
        assert len(free) == 92
        assert sum(t["ok"] for t in free) == (82 if profile == "light" else 87)
        assert ok - sum(t["ok"] for t in occupied) == (948 if profile == "light" else 952)
        if profile == "light":
            assert sum(t["terminal"] and t["side_effect"] for t in rows) == 55
        stats = Counter()
        for t in occupied:
            tools = t["tools"].split()
            before = tools[:tools.index("calendar.create_event")]
            stats["recherche" if "calendar.search_events" in before else "sans", t["ok"]] += 1
        print("  Créneaux occupés (recherche, réussite)", dict(stats))
        assert stats == {
            "light": {("recherche", 0): 8, ("sans", 1): 24, ("sans", 0): 2},
            "high": {("recherche", 0): 21, ("sans", 1): 13},
        }[profile]


def check_g2(cases, busy, fixed, conflict):
    # Le verdict du simulateur est archivé. On vérifie ici les horaires.
    rows = read("rejeu-g2.csv")
    assert len(rows) == len({(r["case"], r["seed"]) for r in rows}) == 41
    assert sum(r["case"] in conflict for r in rows) == 29
    failures = []
    for r in rows:
        assert r["case"] in fixed
        t = cases[r["case"]]
        day, duration = busy[t["date"]], int(t["minutes"])
        assert r["requested"] == t["start"] and r["ok_restored"] == "1"
        assert r["first_free"] == (first_free(day, duration) or "")
        if r["ok"] == "0":
            assert r["case"] in conflict and r["mentions_conflict"] == "1"
            assert r["booked"] == r["first_free"] != r["requested"]
            failures.append(r["case"])
        else:
            assert r["ok"] == "1" and r["booked"] == r["requested"]
    assert len(failures) == 7 and len(set(failures)) == 5
    print("G2 · 41 horaires vérifiés · 7 décalages vers le premier créneau libre")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Exécuter sans l’option -O pour conserver les contrôles.")
    cases, busy, fixed, conflict = load()
    compare(cases, fixed, conflict)
    check_g2(cases, busy, fixed, conflict)
