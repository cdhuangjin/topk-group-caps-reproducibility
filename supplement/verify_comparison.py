"""Frozen DAM-I01 exercise. Source manuscript routines are read-only."""
from itertools import groupby, product
from pathlib import Path
import hashlib
import json
from statistics import median
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
from budget_profile import build_budget_index, count_profile, interval_counts
from count_incremental import count_incremental


def explicit(runs, lower, upper, k, bound):
    """Enumerate bounded cap vectors; materialize surviving positions for tiny rankings."""
    ranking = [g for g, length in runs for _ in range(length)]
    families = [set() for _ in range(bound + 1)]
    for caps in product(*(range(lo, hi + 1) for lo, hi in zip(lower, upper))):
        deficit = sum(upper) - sum(caps)
        if deficit > bound:
            continue
        remaining = list(caps)
        output = []
        for position, group in enumerate(ranking):
            if len(output) == k:
                break
            if remaining[group]:
                output.append(position)
                remaining[group] -= 1
        families[deficit].add(tuple(output))

    def queries():
        for start in range(bound + 1):
            common, either = families[start].copy(), set()
            for end in range(start, bound + 1):
                common.intersection_update(families[end])
                either.update(families[end])
                yield len(common), len(either)

    return (list(map(len, families)), list(queries()))


def present_queries(index):
    return [interval_counts(index, a, b)
            for a in range(len(index)) for b in range(a, len(index))]


def structure_check():
    lower, upper, k, bound = [0, 1, 1], [1, 1, 1], 1, 1
    answers = {}
    for name, order in [("ABC", [0, 1, 2]), ("BAC", [1, 0, 2])]:
        runs = [(g, 1) for g in order]
        index = build_budget_index(runs, lower, upper, k, bound)
        profile, queries = explicit(runs, lower, upper, k, bound)
        assert count_profile(index) == profile == [1, 1]
        assert present_queries(index) == queries
        answers[name] = {"counts": profile, "intersection_union": interval_counts(index, 0, 1)}
    assert answers["ABC"]["intersection_union"] == (0, 2)
    assert answers["BAC"]["intersection_union"] == (1, 1)
    # The five-item certificate matches both marginal distributions.
    lower, upper = [1, 0, 0], [1, 2, 3]
    certificate = []
    for order in ([1,2,1,0,2], [1,2,2,0,1]):
        runs = [(group, len(list(chunk))) for group, chunk in groupby(order)]
        index = build_budget_index(runs, lower, upper, 2, 5)
        profile, queries = explicit(runs, lower, upper, 2, 5)
        assert count_profile(index) == profile == [1,1,2,3,2,1]
        assert present_queries(index) == queries
        start = [index[i][0] - (index[i-1][0] if i else 0) for i in range(6)]
        end = [index[5][i] - (index[5][i+1] if i<5 else 0) for i in range(6)]
        certificate.append((start,end,interval_counts(index,2,4)))
    assert certificate[0][:2] == certificate[1][:2]
    assert [row[-1] for row in certificate] == [(1,4),(0,4)]
    answers["five_item"] = certificate
    return answers


def confirmation():
    n = 10**100
    bounds = [7]
    for bound in bounds:
        index = build_budget_index([(0, n)], [0], [n], n - 4, bound)
        assert count_profile(index) == [1] * (bound + 1)
        for a in range(bound + 1):
            for b in range(a, bound + 1):
                distinct = 1 + max(0, b - max(a, 4))
                assert interval_counts(index, a, b) == (int(distinct == 1), distinct)
    return {"digits": len(str(n)), "counts": 8, "intervals": 36, "disagreements": 0}


def evaluate(family, bound):
    runs, lower, upper, k = [family[key] for key in ("runs", "lower", "upper", "k")]

    def sweep_count():
        return count_profile(build_budget_index(runs, lower, upper, k, bound))

    def separate():
        total = sum(upper)
        return [count_incremental(runs, lower, upper, total - d, k) for d in range(bound + 1)]

    def sweep_with_queries():
        index = build_budget_index(runs, lower, upper, k, bound)
        return count_profile(index), present_queries(index)

    def direct_with_queries():
        return explicit(runs, lower, upper, k, bound)

    functions = {"sweep_count": sweep_count, "separate": separate}
    if family["explicit_oracle"]:
        functions.update(sweep_queries=sweep_with_queries, direct_queries=direct_with_queries)
    expected = {name: fn() for name, fn in functions.items()}
    assert expected["sweep_count"] == expected["separate"]
    if family["explicit_oracle"]:
        assert expected["sweep_queries"] == expected["direct_queries"]
    index = build_budget_index(runs, lower, upper, k, bound)
    a, b = 0, bound
    turnover = [sum((index[d][d] - index[d][d + 1], index[d + 1][d + 1] - index[d][d + 1]))
                for d in range(bound)]
    names = list(functions)
    times = {name: [] for name in names}
    for trial in range(7):
        rotate = trial % len(names)
        for name in names[rotate:] + names[:rotate]:
            tick = perf_counter_ns()
            actual = functions[name]()
            times[name].append(perf_counter_ns() - tick)
            assert actual == expected[name]
    return {"family": family["name"], "B": bound, "profile": expected["sweep_count"],
            "extreme_intersection_union": interval_counts(index,a,b),
            "adjacent_nonzero_turnover": sum(change > 0 for change in turnover),
            "all_range_queries_against_oracle": (bound+1)*(bound+2)//2 if family["explicit_oracle"] else 0,
            "times_ns": times, "medians_ns": {key: median(v) for key,v in times.items()}}


if __name__ == "__main__":
    protocol_file = ROOT / "protocol.json"
    spec = json.loads(protocol_file.read_text(encoding="utf-8-sig"))
    structure = structure_check()
    check = confirmation()
    print(json.dumps({"protocol_sha256": hashlib.sha256(protocol_file.read_bytes()).hexdigest(),
                      "probe_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      "structure_check": structure, "compressed_check": check,
                      "configurations": [evaluate(family, b) for family in spec["performance_families"]
                                         for b in family["bounds"]]}, indent=2))
