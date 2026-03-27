# Use Python 3.11 slim image for a smaller footprint
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables:
# Ensure logs are not buffered, pyc files aren't written
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

# Install basic updates and build dependencies required for native packages (e.g., FAISS if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy everything from current directory into WORKDIR (/app)
# This includes the "app", "rag", "ingestion", and "data" folders.
# NOTE: In production, exclude frontend using .dockerignore
COPY . .

# Expose backend port
EXPOSE 8000

# Start Uvicorn pointing to FastAPIs application
# We use $PORT dynamically for cloud platforms like Azure App Service
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
