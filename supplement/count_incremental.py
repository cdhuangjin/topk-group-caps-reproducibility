"""Count distinct lists by maintaining a truncated product across cutoffs."""
from verify_distinct_counts import add_group, count_by_bounds


def remove_group(table, cap, lower, upper):
    """Divide out the group factor using a diagonal sliding sum."""
    width = len(table)
    span = min(width - 1, max(0, cap - lower))
    if span == 0:
        return table
    gap = upper - cap
    quotient = [[0] * width for _ in range(width)]
    previous = [0] * width
    for loss in range(width):
        window = [0] * width
        for bound in range(1, width):
            value = previous[bound - 1]
            if loss >= 1 and bound >= gap + 1:
                value += quotient[loss - 1][bound - gap - 1]
            if loss > span and bound > gap + span:
                value -= quotient[loss - span - 1][bound - gap - span - 1]
            window[bound] = value
        quotient[loss] = [coefficient - excluded
                          for coefficient, excluded in zip(table[loss], window)]
        previous = window
    return quotient


def count_incremental(runs, lower, upper, total, k):
    if k == 0:
        return 1

    return sum(size for size, *_ in count_blocks(runs, lower, upper, total, k))


def count_blocks(runs, lower, upper, total, k):
    """Yield nonempty blocks with a prefix array valid until the next yield."""
    deficit = sum(upper) - total
    capped = [0] * len(upper)
    prefix = [0] * len(upper)
    seen = 0
    table = None

    for group, length in runs:
        prefix[group] += length
        previous_cap = capped[group]
        survivors = min(length, upper[group] - previous_cap)
        first = max(1, k - seen)
        last = min(survivors, k + deficit - seen)
        if first <= last:
            if table is None:
                capped[group] += first - 1
                table = [[0] * (deficit + 1) for _ in range(deficit + 1)]
                table[0][0] = 1
                slack = 0
                for q, lo, hi in zip(capped, lower, upper):
                    table = add_group(table, q, lo, hi, False)
                    slack += hi - max(lo, q)

            for offset in range(first, last + 1):
                old_q = capped[group]
                new_q = previous_cap + offset
                quotient = remove_group(table, old_q, lower[group], upper[group])
                slack += max(lower[group], old_q) - max(lower[group], new_q)
                loss = seen + offset - k
                capped[group] = new_q
                if slack + loss >= deficit:
                    size = sum(quotient[loss])
                    if size:
                        yield size, capped, group, loss, loss
                table = add_group(quotient, new_q, lower[group], upper[group], False)

        capped[group] = previous_cap + survivors
        seen += survivors

    first_loss = max(0, seen - k + 1)
    last_loss = min(seen, deficit)
    if first_loss <= last_loss:
        size = count_by_bounds(prefix, lower, upper, deficit, None, first_loss, last_loss)
        if size:
            yield size, prefix, None, first_loss, last_loss
