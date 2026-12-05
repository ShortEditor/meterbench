# Results

Model: `qwen/qwen3.8-27b`  |  tasks scored: 65

| Task | clean | mild | hard |
|---|---|---|---|
| read | 7/10 (70%) | 5/6 (83%) | 4/5 (80%) |
| digit_at | 4/5 (80%) | 5/5 (100%) | 5/5 (100%) |
| compare | 5/5 (100%) | 4/5 (80%) | 3/5 (60%) |
| usage | 1/5 (20%) | 1/5 (20%) | 1/4 (25%) |
| **all** | 17/25 (68%) | 15/21 (71%) | 13/19 (68%) |

## Most common digit confusions (true -> read), full-reading task

- 8 read as 9: 2 times
- 7 read as 1: 2 times
- 6 read as 5: 2 times
- 8 read as 0: 1 times

## Example failures

| id | truth | model answer |
|---|---|---|
| read-clean-01 | 86570.2 | 96510.2 |
| read-clean-03 | 16387.7 | 16387.1 |
| read-clean-08 | 88600.0 | 98600.0 |
| read-mild-02 | 38698.0 | 38598.0 |
| read-hard-03 | 08340.6 | 340.5 |
| digit_at-clean-02 | 7 | 1 |
| compare-mild-04 | B | A |
| compare-hard-01 | B | A |
| compare-hard-02 | B | A |
| usage-clean-00 | 768.4 | 74.4 |
| usage-clean-01 | 246.2 | 124.2 |
| usage-clean-02 | 250.5 | 258.5 |
