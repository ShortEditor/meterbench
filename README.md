# MeterBench: a visual task factory for electricity-meter reading

Innodata AI Hackathon, Track 2 (Visual Task Factory). Solo entry by Naga Ganesh Eswar Gangisetty.

**Visual problem with practical impact:** in India, many people read, photograph and report electricity meters
(self-reading apps, shared-meter billing, field audits). The photos are often blurry, tilted or have glare.
MeterBench builds meter photos whose answers are known by construction, checks them with an independent decoder,
and measures where a multimodal model breaks.

## What the pipeline does

1. **Render** (`meterbench/render.py`): draws a 7-segment kWh display (5 black digits + 1 red decimal digit, ghost
   segments, decimal point) from a random reading, then applies one of three degradation levels:
   `clean`, `mild` (small rotation, blur, noise), `hard` (rotation, perspective, strong blur, noise, low contrast, glare).
2. **Generate tasks** (`meterbench/tasks.py`): four task types with different behaviour, not rewordings:
   - `read`: read the full number (for example `04827.3`)
   - `digit_at`: name the digit at a given position
   - `compare`: two meters stacked in one image, which one is higher
   - `usage`: previous and current meter, how many kWh were used (needs two readings plus subtraction)
   Digits that models often confuse (1/7, 3/8, 5/6, 0) are over-sampled.
3. **Verify** (`meterbench/verify.py`): an independent pixel decoder (column projection, blob finding, 7-segment
   sampling). It never sees the renderer code or the label. A task is kept only when it decodes the clean render of
   every meter in the task back to the label. The same verified reading is then degraded, so the answer is unchanged.
4. **Evaluate** (`meterbench/evaluate.py`): sends each image + question to any OpenAI-compatible vision endpoint
   (keys only from the environment), parses the reply, scores it.
5. **Validate the validator** (`meterbench/mutation.py`): deliberately corrupts labels and breaks renderer segments, and
   checks that the verifier catches it.
6. **Report** (`meterbench/report.py`): accuracy table, digit confusions, failure examples, chart.

## Run it

```bash
pip install -r requirements.txt matplotlib
python -m meterbench generate --out outputs --per-cell 10 --seed 2026   # 120 verified tasks, no network
python -m meterbench baseline --n 200                                   # classical decoder accuracy
python -m meterbench mutate                                             # mutation tests
export GROQ_API_KEY=...                                                 # or MB_API_KEY / MB_API_KEY_FILE
python -m meterbench evaluate --per-cell 5                              # scores a vision model (free tier is slow)
python -m meterbench report
```

Runs are repeatable: the seed fixes every reading and every degradation.

## Sample outputs and evidence in this repo

- `outputs/images/` and `outputs/tasks.jsonl`: 120 generated tasks (question, answer, reading, level, `verified: true`)
- `outputs/results.jsonl`: raw model replies and scores for the tasks that were scored
- `results/report.md`, `results/accuracy.png`, `results/summary.json`: findings
- `results/mutation.json`: mutation test results
- `results/classical_baseline.json`: classical decoder accuracy by level
- `TECHNICAL.md`: design decisions, assumptions, tools and limits

## Honest limits

- Images are synthetic. Real photos will differ.
- One model was scored (`qwen/qwen3.8-27b` through Groq's free tier, the only vision model available to the author's key). 65 tasks were scored, so differences between levels are small-sample results, not statistics.
- The `Dockerfile` was written but not run in the author's environment (no Docker available there).
- Built with AI coding tools (see `TECHNICAL.md`). The author designed and directed the project; full review is the author's responsibility.
