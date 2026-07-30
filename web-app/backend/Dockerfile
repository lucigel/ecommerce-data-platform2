FROM python:3.12-slim AS base

WORKDIR /app

# Install system dependencies (libgomp1 is required by onnxruntime / fastembed)
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev libgomp1 && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e "."

# Copy application code
COPY . .

# Run
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
