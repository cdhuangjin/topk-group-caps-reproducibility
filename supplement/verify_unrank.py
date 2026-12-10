"""Verify both index entry points against independent cap enumeration."""
from itertools import groupby, product
from random import Random

from unrank_topk import ListIndex, unrank
from verify_distinct_counts import oracle


def ordered_keys(ranking, selections, m, k):
    keys = set()
    for selection in selections:
        items = selection[:k]
        terminal = items[-1] if k and len(items) == k else len(ranking)
        counts = tuple(sum(ranking[j] == g for j in items) for g in range(m))
        keys.add((terminal, counts))
    return sorted(keys)


def verify_index(runs, lower, upper, total, k, expected):
    index = ListIndex(iter(runs), lower, upper, total, k)
    assert index.size == len(expected), (runs, lower, upper, total, k, index.size, expected)

    def one_off(i):
        return unrank(iter(runs), lower, upper, total, k, i)

    # Read in reverse order to exercise random access on the reusable index.
    for i in reversed(range(len(expected))):
        assert index.get(i) == expected[i], (runs, lower, upper, total, k, i)
        assert one_off(i) == expected[i], (runs, lower, upper, total, k, i)
    for bad in (-1, len(expected)):
        for lookup in (index.get, one_off):
            try:
                lookup(bad)
            except IndexError:
                pass
            else:
                raise AssertionError(f'accepted out-of-range ordinal {bad}')
    return len(expected)


def verify_menu(ranking, lower, upper, limits):
    runs = [(g, sum(1 for _ in items)) for g, items in groupby(ranking)]
    settings = queries = mixed = 0
    for total, selections in oracle(ranking, lower, upper).items():
        for k in limits:
            keys = ordered_keys(ranking, selections, len(upper), k)
            if k and keys[0][0] < len(ranking) and keys[-1][0] == len(ranking):
                mixed += 1
            queries += verify_index(runs, lower, upper, total, k, [counts for _, counts in keys])
            settings += 1
    return settings, queries, mixed


def report_suite(label, menus):
    settings = queries = mixed = 0
    for ranking, lower, upper, limits in menus:
        cases, ordinals, mixed_cases = verify_menu(ranking, lower, upper, limits)
        settings += cases
        queries += ordinals
        mixed += mixed_cases
    print(f'{label}: {settings} settings, {queries} ordinal queries, '
          f'{mixed} mixed settings, 0 disagreements', flush=True)
    return mixed


def exhaustive_menus(m, max_upper):
    bounds = [(lo, hi) for hi in range(max_upper + 1) for lo in range(hi + 1)]
    for n in range(5):
        for ranking in product(range(m), repeat=n):
            for intervals in product(bounds, repeat=m):
                lower, upper = zip(*intervals)
                yield ranking, lower, upper, range(n + 2)


def seeded_menus():
    rng = Random(269211)
    for _ in range(300):
        m = rng.randint(3, 5)
        n = rng.randint(0, 8)
        ranking = [rng.randrange(m) for _ in range(n)]
        upper = [rng.randrange(4) for _ in range(m)]
        lower = [rng.randrange(hi + 1) for hi in upper]
        yield ranking, lower, upper, range(n + 2)


def main():
    runs = [(0, 1), (1, 1), (2, 1)]
    expected = [(1, 1, 0), (0, 1, 1), (1, 0, 1)]
    lower = (0, 0, 0)
    for upper, vectors in [((1, 1, 1), expected),
                           ((2, 1, 1), expected + [(1, 0, 0)])]:
        keys = ordered_keys((0, 1, 2), oracle((0, 1, 2), lower, upper)[2], 3, 2)
        assert [counts for _, counts in keys] == vectors
        verify_index(runs, lower, upper, 2, 2, vectors)
    verify_index([(0, 1)], (0,), (2,), 1, 2, [(1,)])
    print('3 focused regressions: 8 ordinal queries, 0 disagreements', flush=True)

    report_suite('Two-group exhaustive index', exhaustive_menus(2, 2))
    report_suite('Three-group exhaustive index', exhaustive_menus(3, 1))
    assert report_suite('Seeded multigroup index', seeded_menus()) > 0

    n = 10**100
    expected = [(n - d, n - 5 + d) for d in range(5, -1, -1)]
    verify_index([(0, n), (1, n)], (0, 0), (n, n), 2*n - 5, 2*n - 4, expected)
    print('6 exact indices on compressed short outputs passed', flush=True)


if __name__ == '__main__':
    main()
