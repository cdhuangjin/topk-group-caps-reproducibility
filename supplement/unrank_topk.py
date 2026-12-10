"""Unrank attainable lists in cutoff and then lexicographic order."""
from bisect import bisect_right
from count_incremental import count_blocks
from verify_distinct_counts import add_group


def cumulative(table):
    result = [row.copy() for row in table]
    for i, row in enumerate(result):
        for j in range(len(row)):
            if j:
                row[j] += row[j - 1]
        if i:
            for j in range(len(row)):
                row[j] += result[i - 1][j]
    return result


def unrank(runs, lower, upper, total, k, index):
    if index < 0:
        raise IndexError(index)
    if k == 0:
        if index == 0:
            return (0,) * len(upper)
        raise IndexError(index)

    for size, prefix, forced, first, last in count_blocks(runs, lower, upper, total, k):
        if index < size:
            return unrank_block(prefix, lower, upper, sum(upper) - total,
                                forced, first, last, index)
        index -= size
    raise IndexError('list index out of range')


class ListIndex:
    """Reusable block index for a fixed ranking, cap menu, and K."""

    def __init__(self, runs, lower, upper, total, k):
        self.lower = tuple(lower)
        self.upper = tuple(upper)
        self.deficit = sum(self.upper) - total
        self.k = k
        self.ends = []
        self.blocks = []
        self.size = 1 if k == 0 else 0
        if k:
            for size, prefix, forced, first, last in count_blocks(
                    runs, self.lower, self.upper, total, k):
                self.size += size
                self.ends.append(self.size)
                self.blocks.append((tuple(prefix), forced, first, last))

    def get(self, index):
        if not 0 <= index < self.size:
            raise IndexError(index)
        if self.k == 0:
            return (0,) * len(self.upper)
        block = bisect_right(self.ends, index)
        start = self.ends[block - 1] if block else 0
        prefix, forced, first, last = self.blocks[block]
        return unrank_block(prefix, self.lower, self.upper, self.deficit,
                            forced, first, last, index - start)


def unrank_block(prefix, lower, upper, deficit, forced, first, last, index):
    slack = sum(hi - max(lo, min(a, hi))
                for a, lo, hi in zip(prefix, lower, upper))
    first = max(first, deficit - slack)

    def build_suffixes():
        grid = [[0] * (deficit + 1) for _ in range(last + 1)]
        grid[0][0] = 1
        suffixes = [None] * (len(prefix) + 1)
        suffixes[-1] = cumulative(grid)
        for i in reversed(range(len(prefix))):
            grid = add_group(grid, prefix[i], lower[i], upper[i], i == forced)
            suffixes[i] = cumulative(grid)
        return suffixes

    min_tables = build_suffixes()

    def query(table, loss, bound):
        low, high = max(0, first - loss), last - loss
        if high < low or bound < 0:
            return 0
        return table[high][bound] - (table[low - 1][bound] if low else 0)

    counts = []
    loss = low_deficit = 0
    for i, (a, lo, hi) in enumerate(zip(prefix, lower, upper)):
        top = min(a, hi)
        bottom = max(min(a, lo), top - (last - loss))
        if i == forced:
            bottom = max(bottom, a)
        for c in range(bottom, top + 1):
            next_loss = loss + top - c
            next_low = low_deficit + (hi - c if c < a else 0)
            size = query(min_tables[i + 1], next_loss, deficit - next_low)
            if index < size:
                counts.append(c)
                loss, low_deficit = next_loss, next_low
                break
            index -= size
        else:
            raise AssertionError('valid index did not select a branch')
    return tuple(counts)
