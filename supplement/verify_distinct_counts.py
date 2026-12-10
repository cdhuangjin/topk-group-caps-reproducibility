"""Check the distinct-output counting recurrence against cap enumeration."""
from collections import Counter
from itertools import groupby, product
from random import Random


def count(runs, lower, upper, total, k, recurrence=None):
    if k == 0:
        return 1
    deficit = sum(upper) - total
    prefix = [0] * len(upper)
    answer = 0

    def at_cutoff(last_group, first_loss, target_loss):
        states = Counter({(0, 0, 0): 1})
        for i, (a, lo, hi) in enumerate(zip(prefix, lower, upper)):
            top = min(a, hi)
            bottom = max(min(a, lo), top - target_loss)
            if i == last_group:
                bottom = max(bottom, a)
            next_states = Counter()
            for c in range(bottom, top + 1):
                loss = top - c
                min_d = hi - c if c < a else 0
                max_d = hi - c if c < a else hi - max(lo, c)
                for (used, mn, mx), ways in states.items():
                    if used + loss <= target_loss and mn + min_d <= deficit:
                        key = (used + loss, mn + min_d, min(deficit, mx + max_d))
                        next_states[key] += ways
            states = next_states
        return sum(ways for (loss, _, mx), ways in states.items()
                   if loss >= first_loss and mx == deficit)

    if recurrence is not None:
        def at_cutoff(last_group, first_loss, target_loss):
            return recurrence(prefix, lower, upper, deficit,
                              last_group, first_loss, target_loss)

    upper_seen = 0
    for group, length in runs:
        old_prefix = prefix[group]
        survivors = min(length, max(0, upper[group] - old_prefix))
        first = max(1, k - upper_seen)
        last = min(survivors, k + deficit - upper_seen)
        for offset in range(first, last + 1):
            prefix[group] = old_prefix + offset
            loss = upper_seen + offset - k
            answer += at_cutoff(group, loss, loss)
        prefix[group] = old_prefix + length
        upper_seen += survivors
    first_loss = max(0, upper_seen - k + 1)
    last_loss = min(upper_seen, deficit)
    if first_loss <= last_loss:
        answer += at_cutoff(None, first_loss, last_loss)
    return answer


def add_group(states, a, lo, hi, forced):
    target_loss = len(states) - 1
    max_sum = len(states[0]) - 1
    top = min(a, hi)
    gap = hi - top
    first = top - min(top, a - 1)
    last = top - lo
    differences = [[0] * (max_sum + 1) for _ in range(target_loss + 1)]
    next_states = [[0] * (max_sum + 1) for _ in range(target_loss + 1)]
    for loss, row in enumerate(states):
        for bound, ways in enumerate(row):
            if not ways:
                continue
            if a <= hi:
                next_states[loss][bound] += ways
            if forced:
                continue
            end = min(last, target_loss - loss, max_sum - bound - gap)
            if first <= end:
                differences[loss + first][bound + gap + first] += ways
                if loss + end < target_loss and bound + gap + end < max_sum:
                    differences[loss + end + 1][bound + gap + end + 1] -= ways
    for loss, row in enumerate(differences):
        for bound in range(max_sum + 1):
            if loss and bound:
                row[bound] += differences[loss - 1][bound - 1]
            next_states[loss][bound] += row[bound]
    return next_states


def count_by_bounds(prefix, lower, upper, deficit, last_group,
                    first_loss, target_loss):
    slack = sum(hi - max(lo, min(a, hi))
                for a, lo, hi in zip(prefix, lower, upper))
    first_loss = max(first_loss, deficit - slack)
    if first_loss > target_loss:
        return 0
    states = [[0] * (deficit + 1) for _ in range(target_loss + 1)]
    states[0][0] = 1
    for i, (a, lo, hi) in enumerate(zip(prefix, lower, upper)):
        states = add_group(states, a, lo, hi, i == last_group)
    return sum(sum(row) for row in states[first_loss:])


def oracle(ranking, lower, upper):
    menus = {}
    for caps in product(*(range(lo, hi + 1) for lo, hi in zip(lower, upper))):
        seen = [0] * len(caps)
        kept = []
        for j, group in enumerate(ranking):
            seen[group] += 1
            if seen[group] <= caps[group]:
                kept.append(j)
        menus.setdefault(sum(caps), []).append(tuple(kept))
    return menus


def main():
    rng = Random(9317)
    checks = 0
    for _ in range(2000):
        m = rng.randint(1, 5)
        ranking = [rng.randrange(m) for _ in range(rng.randrange(12))]
        upper = [rng.randrange(6) for _ in range(m)]
        lower = [rng.randrange(hi + 1) for hi in upper]
        runs = [(g, sum(1 for _ in items)) for g, items in groupby(ranking)]
        for total, kept in oracle(ranking, lower, upper).items():
            for k in range(len(ranking) + 2):
                expected = len({items[:k] for items in kept})
                actual = count(runs, lower, upper, total, k)
                fast = count(runs, lower, upper, total, k, count_by_bounds)
                assert fast == expected, (ranking, lower, upper, total, k, fast, expected)
                assert actual == expected, (ranking, lower, upper, total, k, actual, expected)
                checks += 1
    print(f'{checks} cutoff-count comparisons passed')

    long_run = 10**100
    runs = [(0, long_run), (1, long_run)]
    upper = [long_run, long_run]
    total = 2 * long_run - 5
    for k, expected in [(0, 1), (long_run - 5, 1),
                        (long_run - 4, 2), (long_run, 6),
                        (total, 6), (total + 1, 6)]:
        assert count(iter(runs), [0, 0], upper, total, k, count_by_bounds) == expected
        assert count(iter(runs), [0, 0], upper, total, k) == expected
    print('6 closed-form cases on 101-digit run lengths passed')


if __name__ == '__main__':
    main()
