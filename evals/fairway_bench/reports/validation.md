# Fairway-Bench validation report

- Generated: 2026-12-17 15:54 UTC
- Fairway commit: `f462915b0e8278a0f9e1fdd4d82a0b40fb92a76b`
- **40 of 40 tasks valid**: hidden tests fail at the base commit, and pass, together with the full suite, once the gold patch is applied.

## By category and language

| Category | Python | C# | Total | Valid |
|---|---|---|---|---|
| bug | 12 | 3 | 15 | 15 |
| feature | 12 | 3 | 15 | 15 |
| refactor | 4 | 1 | 5 | 5 |
| security | 4 | 1 | 5 | 5 |
| **all** | 32 | 8 | 40 | 40 |

## Tasks

| Task | Category | Lang | Base: hidden tests | Gold: hidden | Gold: full suite | Valid | Why the base fails |
|---|---|---|---|---|---|---|---|
| FB-01 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 12 passed, 1 warning in 0.61s` |
| FB-02 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `3 failed, 1 warning in 0.21s` |
| FB-03 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `2 failed, 1 passed, 1 warning in 0.13s` |
| FB-04 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `3 failed, 1 warning in 0.26s` |
| FB-05 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `2 failed, 1 warning in 0.09s` |
| FB-06 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 6 passed, 1 warning in 0.25s` |
| FB-07 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `2 failed, 1 passed, 1 warning in 0.14s` |
| FB-08 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 4 passed, 1 warning in 0.17s` |
| FB-09 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `4 failed, 1 warning in 0.20s` |
| FB-10 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `2 failed, 1 passed, 1 warning in 0.14s` |
| FB-11 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `2 failed, 1 warning in 0.11s` |
| FB-12 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 1 warning in 0.09s` |
| FB-13 | feature | python | ✅ fail | ✅ pass | ✅ pass | yes | `8 failed, 39 passed, 1 warning in 0.52s` |
| FB-14 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 3 passed, 1 warning in 0.26s` |
| FB-15 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 3 passed, 1 warning in 0.26s` |
| FB-16 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 3 passed, 1 warning in 0.24s` |
| FB-17 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 37 passed, 1 warning in 0.05s` |
| FB-18 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 4 passed, 1 warning in 0.33s` |
| FB-19 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 3 passed, 1 warning in 0.48s` |
| FB-20 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 2 passed, 1 warning in 0.14s` |
| FB-21 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 1 passed, 1 warning in 0.17s` |
| FB-22 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `2 failed, 2 passed, 1 warning in 0.19s` |
| FB-23 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `3 failed, 5 passed, 1 warning in 0.25s` |
| FB-24 | bug | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 5 passed, 1 warning in 0.36s` |
| FB-25 | security | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 3 passed, 1 warning in 0.26s` |
| FB-26 | security | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 3 passed, 1 warning in 0.29s` |
| FB-27 | security | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 4 passed, 1 warning in 0.33s` |
| FB-28 | refactor | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 warning, 1 error in 0.07s` |
| FB-29 | refactor | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 warning, 1 error in 0.07s` |
| FB-30 | refactor | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 warning, 1 error in 0.06s` |
| FB-31 | refactor | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 warning, 1 error in 0.10s` |
| FB-32 | bug | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `Failed!  - Failed:     2, Passed:    14, Skipped:     0, Total:    16…` |
| FB-33 | bug | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `Failed!  - Failed:     2, Passed:    17, Skipped:     0, Total:    19…` |
| FB-34 | bug | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `Failed!  - Failed:     1, Passed:    19, Skipped:     0, Total:    20…` |
| FB-35 | feature | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `IngestPipelineTests.cs(49,41): error CS1061: 'IngestStats' does not c…` |
| FB-36 | feature | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `Failed!  - Failed:     6, Passed:    23, Skipped:     0, Total:    29…` |
| FB-37 | feature | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `GeoTests.cs(45,68): error CS1061: 'Port' does not contain a definitio…` |
| FB-38 | refactor | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `IngestPipelineTests.cs(12,49): error CS1729: 'IngestPipeline' does no…` |
| FB-39 | security | csharp | ✅ fail | ✅ pass | ✅ pass | yes | `MessageParserTests.cs(35,53): error CS0117: 'MessageParser' does not …` |
| FB-40 | security | python | ✅ fail | ✅ pass | ✅ pass | yes | `1 failed, 1 passed, 1 warning, 7 errors in 0.15s` |
