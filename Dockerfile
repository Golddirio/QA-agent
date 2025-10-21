# Use an official Python runtime as base image
FROM python:3.11-slim

# Set working directory inside container
WORKDIR /app/src/v1

# Copy dependency list
COPY requirements.txt /app/

# Install dependencies
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy source code into container
COPY src/ /app/src/

# Copy .env if you want (better to load at runtime)
COPY .env /app/

# Set environment variables (optional)
ENV PYTHONUNBUFFERED=1

# Run your app (change if entrypoint is different)
CMD ["python", "gradio_main.py"]
