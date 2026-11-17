FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Render provides PORT environment variable
ENV PORT=5000
EXPOSE 5000

# Health check
HEALTHCHECK CMD curl --fail http://localhost:${PORT}/ || exit 1

# Run Flask app
CMD ["python", "app.py"]
