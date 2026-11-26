FROM python:3.11-slim

WORKDIR /app
RUN addgroup --system appgroup && adduser --system --group appuser

RUN pip install --no-cache-dir fastapi==0.110.0 uvicorn==0.28.0
COPY main.py .

RUN chown -R appuser:appgroup /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
