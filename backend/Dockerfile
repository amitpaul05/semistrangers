# ---- Build Stage ----
FROM python:3.12-alpine AS builder

WORKDIR /app

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Every dependency ships a ready-made Alpine wheel, so no compiler is needed.
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary :all: -r requirements.txt


# ---- Runtime Stage ----
FROM python:3.12-alpine AS runner

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

RUN apk add --no-cache dumb-init

COPY --from=builder /opt/venv /opt/venv

COPY . .

RUN chmod +x entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["dumb-init", "--", "./entrypoint.sh"]
