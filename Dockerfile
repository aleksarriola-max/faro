FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY faro faro
ENV FARO_DB=/data/faro.db
RUN mkdir -p /data
ENV PORT=8080
EXPOSE 8080
# Maritime sets PORT itself. One process on purpose: the queue has a single worker.
CMD ["sh", "-c", "exec uvicorn faro.web:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips '*'"]
