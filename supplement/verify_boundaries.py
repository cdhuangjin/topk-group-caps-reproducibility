from itertools import groupby, product, combinations
from math import comb
from verify_distinct_counts import count, count_by_bounds, oracle

bounds = [(lo, hi) for hi in range(4) for lo in range(hi + 1)]
cases = 0
for n in range(6):
    for ranking in product(range(2), repeat=n):
        runs = [(g, len(list(items))) for g, items in groupby(ranking)]
        for pair in product(bounds, repeat=2):
            lower, upper = zip(*pair)
            for total, lists in oracle(ranking, lower, upper).items():
                for k in range(n + 2):
                    expected = len({items[:k] for items in lists})
                    assert count(runs, lower, upper, total, k, count_by_bounds) == expected
                    cases += 1
print(f'{cases} exhaustive small-rank comparisons passed')

coefficients = 0
for m in range(1, 5):
    for weights in product(range(1, 4), repeat=m):
        B = sum(weights) + 1
        upper = [B + w - 1 for w in weights]
        f = [1]
        for u in upper:
            next_f = [0] * (len(f) + u)
            for i, v in enumerate(f):
                for j in range(u + 1):
                    next_f[i + j] += v
            f = next_f
        for h in range(m + 1):
            targets = [sum(part) for part in combinations(weights, h)]
            for t in range(B):
                s = h * B + t
                coefficient = sum((-1)**i * comb(m, i) * f[s-i]
                                  for i in range(m + 1) if 0 <= s-i < len(f))
                assert coefficient == (-1)**h * targets.count(t)
                coefficients += 1
print(f'{coefficients} exhaustive hardness-coefficient comparisons passed')
