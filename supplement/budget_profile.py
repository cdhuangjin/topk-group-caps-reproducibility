"""Runwise cross-budget counts and set queries for run-length encoded rankings."""
from count_incremental import add_group, remove_group


def build_budget_index(runs, lower, upper, k, b):
    """Return S[a][b'] = number of intervals with L <= a and H >= b'."""
    if not 0 <= b <= sum(hi - lo for lo, hi in zip(lower, upper)):
        raise ValueError("the requested deficit range must be feasible")
    width = b + 1
    if k == 0:
        return [[1] * width for _ in range(width)]
    histogram = [[0] * width for _ in range(width)]

    def product_table(capped):
        table = [[0] * width for _ in range(width)]
        table[0][0] = 1
        slack = 0
        for q, lo, hi in zip(capped, lower, upper):
            table = add_group(table, q, lo, hi, False)
            slack += hi - max(lo, q)
        return table, slack

    def record(row, endpoint):
        hi = min(b, endpoint)
        for low in range(hi + 1):
            histogram[low][hi] += row[low]

    capped = [0] * len(upper)
    seen = 0
    table = None
    for group, length in runs:
        before = capped[group]
        survivors = min(length, upper[group] - before)
        first = max(1, k - seen)
        last = min(survivors, k + b - seen)
        if first <= last:
            if table is None:
                capped[group] += first - 1
                table, slack = product_table(capped)
            # The terminal group is forced throughout this run.
            old = capped[group]
            block = remove_group(table, old, lower[group], upper[group])
            lo, hi = lower[group], upper[group]
            slack_without_group = slack - (hi - max(lo, old))
            for offset in range(first, last + 1):
                new = before + offset
                cutoff_slack = slack_without_group + hi - max(lo, new)
                loss = seen + offset - k
                record(block[loss], cutoff_slack + loss)
            # A candidate in a later run can only follow the entire active run.
            final = before + last
            slack = slack_without_group + hi - max(lo, final)
            table = add_group(block, final, lo, hi, False)
        capped[group] = before + survivors
        seen += survivors

    first = max(0, seen - k + 1)
    last = min(b, seen)
    if first <= last:
        table, slack = product_table(capped)
        for loss in range(first, last + 1):
            record(table[loss], slack + loss)

    for low, row in enumerate(histogram):
        for high in range(b - 1, -1, -1):
            row[high] += row[high + 1]
        if low:
            for high, value in enumerate(histogram[low - 1]):
                row[high] += value
    return histogram


def count_profile(index):
    return [row[deficit] for deficit, row in enumerate(index)]


def interval_counts(index, a, b):
    """Return (intersection across the range, union across the range)."""
    return index[a][b], index[b][a]
