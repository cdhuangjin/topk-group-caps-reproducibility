from itertools import groupby, product
from count_incremental import count_incremental
from verify_distinct_counts import count, count_by_bounds, oracle

bounds = [(lo, hi) for hi in range(4) for lo in range(hi + 1)]
checks = 0
for n in range(6):
    for ranking in product(range(2), repeat=n):
        runs = [(g, len(list(items))) for g, items in groupby(ranking)]
        for pair in product(bounds, repeat=2):
            lower, upper = zip(*pair)
            for total, lists in oracle(ranking, lower, upper).items():
                for k in range(n + 2):
                    expected = len({items[:k] for items in lists})
                    assert count_incremental(iter(runs), lower, upper, total, k) == expected
                    checks += 1
print(f'{checks} exhaustive incremental-count comparisons passed')

N = 10**100
for k in (0, N - 5, N - 4, N, 2*N - 5, 2*N - 4):
    runs = [(0, N), (1, N)]
    assert count_incremental(iter(runs), [0, 0], [N, N], 2*N-5, k) == (
        count(runs, [0, 0], [N, N], 2*N-5, k, count_by_bounds))
print('6 compressed incremental-count comparisons passed')

from random import Random
rng = Random(12733)
checks = 0
for _ in range(800):
    m = rng.randint(3, 7)
    ranking = [rng.randrange(m) for _ in range(rng.randrange(27))]
    runs = [(g, len(list(items))) for g, items in groupby(ranking)]
    upper = [rng.randrange(7) for _ in range(m)]
    lower = [rng.randrange(hi + 1) for hi in upper]
    menus = oracle(ranking, lower, upper)
    for total, lists in menus.items():
        for k in {1, len(ranking) + 1, rng.randrange(len(ranking) + 2)}:
            expected = len({items[:k] for items in lists})
            assert count_incremental(iter(runs), lower, upper, total, k) == expected
            checks += 1
print(f'{checks} seeded multigroup incremental-count comparisons passed')
