# Technical explanation

## Design decisions
- **Answers by construction, then checked.** The renderer draws from a known reading, so labels are exact. A separate
  decoder re-reads the clean render; disagreement would reject the task. This guards against renderer bugs that a
  shared-code check would miss. In this run the verifier rejected 0 of 120 tasks, and mutation tests show it
  would have caught broken data (see below).
- **Variation through behaviour.** Four task types need different skills: transcription, localisation by position,
  comparison across two images, and reading plus subtraction. Three degradation levels add visual difficulty.
  Seeds make every run repeatable.
- **Degradation applied after verification.** The verified clean reading is the single source of truth for the
  degraded image. The classical decoder is also run on degraded images, as a non-learning baseline.

## Validation evidence (all in `results/`)
- Verifier agreement on clean renders: 500/500 in development, 300/300 control in the mutation run.
- Label corruption (one digit changed): 300/300 caught.
- Renderer faults (one segment removed or added on digit 7, 6, 4 or 9): every affected case caught
  (148/148, 139/139, 150/150, 154/154).
- Classical decoder, full reading: clean 200/200, mild 179/200, hard 1/200. So the hard level really is hard
  for non-learning methods.
- Model scoring: `results/report.md`.

## Findings (qwen/qwen3.8-27b, 65 tasks scored; see report for exact counts)
- Reading a single clean meter is mostly right but not reliable: common errors are 8 read as 9, 7 as 1, 6 as 5.
- Degradation level did not lower accuracy in a clear way at this sample size.
- Two-image arithmetic (`usage`) is the weak spot: about 1 in 4 correct, even on clean images. The model often reads a
  digit wrong in one meter or subtracts incorrectly, so the final number is off.
- `compare` is easier than `usage` on clean images and drops on hard images.

## Assumptions and limits
- One scoring run, temperature 0, no retries on wrong answers. One of the 60 planned tasks (`usage-hard-04`) was not
  scored because the free-tier rate limit kept refusing it. A few extra `read` tasks were scored as well.
- Synthetic 7-segment displays only. No analog dials, no real photos.
- No Docker run was done. The `Dockerfile` is untested.

## Reused components and tools
- Python, Pillow, NumPy, Matplotlib (reports only). No other libraries.
- Model under test: `qwen/qwen3.8-27b` via Groq (OpenAI-compatible API), key from the environment.
- AI coding tools were used to write the code and documentation. The author chose the track, the problem and the
  direction. No code or data from other projects or from Harbor/Track 1 repositories was used.
