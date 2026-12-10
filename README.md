# Reproducibility artifact v1.0.0

This bundle accompanies “Exact Cross-Budget Counting of Top-K Lists under Group Caps” by Jin Huang and Dongxian Liao. It contains the source code, synthetic instance specifications and generators, exact verification evidence, and original timing samples for the reviewed manuscript.

## Contents

- supplement/budget_profile.py implements the runwise cross-budget index.
- supplement/budget_candidatewise.py, count_incremental.py, and unrank_topk.py supply the candidatewise and fixed-budget implementations.
- The protocol and result JSON files record the trial inputs, seeds or deterministic cases, and the complete timing samples. The verification inputs and timing families are synthetic. No external datasets are needed.
- timing_rows.tex contains the numeric rows used in Table 3. The two panels come from separate timing runs. The attribution results record the nine-sample count-vector comparison, and the comparison results record the seven-sample all-interval benchmark.

## Verify the archived results

Use Python 3.12. The verification code requires only the standard library. From the top-level directory, run:

    python -B supplement/check_timing_table.py
    python -B supplement/verify_runwise.py

The table verifier checks hashes, matches count vectors on common configurations, and recomputes the reviewed table entries from archived elapsed times. The runwise verification script checks exact integer outputs and factor-removal controls.

## Reproduce checks and collect new timing samples

    python -B supplement/verify_budget_profile.py
    python -B supplement/verify_comparison.py
    python -B supplement/verify_attribution.py

These commands print their results to standard output. Timing samples can vary across machines and runs. They should be saved separately from the archived results. The attribution snapshot is preserved for provenance. Use verify_attribution.py for the portable run. The historical input path and ZIP hash in protocol.json identify the earlier local draft used to freeze the protocol. That draft is not an execution dependency.

The other verify scripts reproduce the fixed-budget, indexing, and hardness-identity checks. The SHA256SUMS.txt manifest records the files in this archive. The archive includes no manuscript or author correspondence.

## Licenses and attribution

- [MIT](LICENSE-MIT) applies to the Python source files in `supplement/`, including the algorithms, instance generators, baselines, timing scripts, and verification scripts.
- [CC BY 4.0](LICENSE-CC-BY-4.0) applies to the experiment protocol and result files in `supplement/`, including the raw timings and exact verification outputs, as well as `timing_rows.tex` and this README.

For attribution, cite Jin Huang and Dongxian Liao, *Reproducibility artifact for Exact Cross-Budget Counting of Top-K Lists under Group Caps*, version 1.0.0, using the [versioned release](https://github.com/cdhuangjin/topk-group-caps-reproducibility/releases/tag/v1.0.0).
