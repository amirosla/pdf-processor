# ── Stage 1: build / install dependencies ────────────────────────────────────
FROM python:3.14-slim AS builder

WORKDIR /build

# Install dependencies into an isolated prefix so the final image stays lean.
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: minimal runtime image ───────────────────────────────────────────
FROM python:3.14-slim

# Non-root user for security best practice.
RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

# Copy installed packages from builder stage.
COPY --from=builder /install /usr/local

# Copy application source.
COPY pdf_processor/ ./pdf_processor/

# Switch to non-root user.
USER appuser

# The container executes one PDF operation per run and exits.
# Files are expected to be bind-mounted at the paths given via INPUT_FILES /
# OUTPUT_PATH environment variables.
ENTRYPOINT ["python", "-m", "pdf_processor"]
