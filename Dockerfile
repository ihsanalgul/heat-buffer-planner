FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY data ./data
USER nobody
EXPOSE 8000
CMD ["uvicorn", "planner.api:app_from_environment", "--factory", "--host", "0.0.0.0", "--port", "8000"]
