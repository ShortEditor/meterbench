FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt matplotlib
COPY meterbench ./meterbench
# generate tasks, run mutation tests and the classical baseline (no network or key needed)
CMD python -m meterbench generate --out outputs --per-cell 10 --seed 2026 && \
    python -m meterbench baseline --n 200 && python -m meterbench mutate
# To score a vision model, pass a key in the environment:
#   docker run -e GROQ_API_KEY=... <image> python -m meterbench evaluate --per-cell 5
