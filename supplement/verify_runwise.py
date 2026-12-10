"""Frozen runwise candidate gate and independent exact check."""
from pathlib import Path
from itertools import groupby
from random import Random
import hashlib
import json

from verify_comparison import explicit, present_queries, ROOT
import budget_candidatewise as reference
import budget_profile as runwise


def checked_with_counters(module, runs, lo, hi, k, b):
    calls = 0
    impl = module.remove_group

    def counted(*args):
        nonlocal calls
        calls += 1
        return impl(*args)

    module.remove_group = counted
    try:
        index = module.build_budget_index(runs, lo, hi, k, b)
    finally:
        module.remove_group = impl
    return index, calls


def test_random(seed, num, oracle_limit):
    rng = Random(seed)
    cells = queries = 0
    for case in range(num):
        m = rng.randint(1, 5)
        raw = [rng.randrange(m) for _ in range(rng.randint(0, 16))]
        runs = [(g, len(list(chunk))) for g, chunk in groupby(raw)]
        hi = [rng.randrange(5) for _ in range(m)]
        lo = [rng.randint(0, cap) for cap in hi]
        k = rng.randrange(len(raw) + 3)
        b = rng.randrange(1 + sum(u - l for u, l in zip(hi, lo)))
        result = runwise.build_budget_index(runs, lo, hi, k, b)
        assert result == reference.build_budget_index(runs, lo, hi, k, b), (seed, case)
        cells += (b+1)**2
        if case < oracle_limit:
            diag, expected = explicit(runs, lo, hi, k, b)
            assert runwise.count_profile(result) == diag and present_queries(result) == expected
            queries += len(expected)
    return {"instances": num, "cells": cells, "oracle_instances": oracle_limit, "oracle_queries": queries}


def control(name, runs, lo, hi, k, b, expected_new):
    legacy, previous = checked_with_counters(reference, runs, lo, hi, k, b)
    candidate, current = checked_with_counters(runwise, runs, lo, hi, k, b)
    assert candidate == legacy
    assert (previous, current) == (b+1, expected_new), (name,previous,current)
    return {"name": name, "B": b, "candidatewise": previous, "runwise": current}


if __name__ == "__main__":
    spec_path = ROOT / "runwise_protocol.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    gate = test_random(spec["seed_gate"], 2500, 300)
    controls = [
        control("one_run_window", [(0,96),(1,16)], [0,0],[96,16],32,48,1),
        control("alternating_window", [(i%2,1) for i in range(112)], [0,0],[56,56],32,48,49),
    ]
    confirmation = test_random(spec["seed_confirm"], 500, 0)
    n = 10**100
    controls.append(control("101_digit_centered_window", [(0,n),(1,n)], [0,0],[n,n],n-20,31,2))
    print(json.dumps({"protocol_sha256": hashlib.sha256(spec_path.read_bytes()).hexdigest(),
                      "implementation_sha256": hashlib.sha256((ROOT / "budget_profile.py").read_bytes()).hexdigest(),
                      "gate": gate, "confirmation": confirmation, "controls": controls}, indent=2))
