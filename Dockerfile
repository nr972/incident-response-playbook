FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY pyproject.toml ./
RUN pip install --no-cache-dir .

# Copy application code
COPY . .

# Create templates
RUN python -m scripts.create_templates

# Expose ports
EXPOSE 8000 8501

# Default: start API (override in docker-compose for frontend)
CMD ["uvicorn", "irp_app.main:app", "--host", "0.0.0.0", "--port", "8000"]
