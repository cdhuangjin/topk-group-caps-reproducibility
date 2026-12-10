"""Compare the budget sweep to exhaustive cap outputs and repeated exact runs."""
from itertools import groupby
import json
import platform
from random import Random
from statistics import median
from time import perf_counter

from budget_profile import build_budget_index, count_profile, interval_counts
from count_incremental import count_incremental
from verify_distinct_counts import oracle


def rerun(runs, lower, upper, k, bound):
    return [count_incremental(runs, lower, upper, sum(upper) - d, k)
            for d in range(bound + 1)]


def validate():
    rng = Random(1847)
    points = intervals = 0
    for _ in range(12000):
        m = rng.randint(1, 4)
        ranking = [rng.randrange(m) for _ in range(rng.randint(0, 10))]
        upper = [rng.randrange(6) for _ in range(m)]
        lower = [rng.randrange(u + 1) for u in upper]
        k = rng.randrange(len(ranking) + 4)
        bound = rng.randrange(1 + sum(u - l for u, l in zip(upper, lower)))
        runs = [(g, len(list(run))) for g, run in groupby(ranking)]
        menus = oracle(ranking, lower, upper)
        families = [{out[:k] for out in menus[sum(upper) - d]}
                    for d in range(bound + 1)]
        index = build_budget_index(runs, lower, upper, k, bound)
        assert count_profile(index) == list(map(len, families))
        points += bound + 1
        for a in range(bound + 1):
            for b in range(a, bound + 1):
                window = families[a:b + 1]
                assert interval_counts(index, a, b) == (
                    len(set.intersection(*window)), len(set.union(*window)))
                intervals += 1
    n = 10**100
    assert count_profile(build_budget_index([(0, n)], [0], [n], n - 4, 6)) == [1] * 7
    index = build_budget_index([(0, 1), (1, 1), (2, 1)], [0, 1, 1], [1, 1, 1], 1, 1)
    assert count_profile(index) == [1, 1] and interval_counts(index, 0, 1) == (0, 2)
    return {"scenarios": 12000, "count_points": points, "interval_pairs": intervals,
            "targeted": 2, "disagreements": 0}


def timed(call):
    start = perf_counter()
    result = call()
    return result, perf_counter() - start


def benchmark():
    m = 8
    runs = [(g, 4) for _ in range(3) for g in range(m)]
    lower, upper = [0] * m, [12] * m
    rows = []
    for bound in (8, 16, 32, 48):
        def once():
            return count_profile(build_budget_index(runs, lower, upper, 66, bound))
        def many():
            return rerun(runs, lower, upper, 66, bound)
        assert once() == many()
        sweep_times, rerun_times = [], []
        for rep in range(5):
            if rep % 2:
                expected, repeat_s = timed(many)
                actual, sweep_s = timed(once)
            else:
                actual, sweep_s = timed(once)
                expected, repeat_s = timed(many)
            assert actual == expected
            sweep_times.append(sweep_s)
            rerun_times.append(repeat_s)
        rows.append({"B": bound, "sweep_s": sweep_times, "rerun_s": rerun_times,
                     "sweep_median_s": median(sweep_times),
                     "rerun_median_s": median(rerun_times)})
    return rows


if __name__ == "__main__":
    print(json.dumps({"python": platform.python_version(), "platform": platform.platform(),
                      "processor": platform.processor(), "validation": validate(),
                      "timing": benchmark()}, indent=2))
