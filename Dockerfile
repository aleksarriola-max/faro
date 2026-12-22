FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY faro faro
# The open language model, checked by hash. If the download fails the image still builds and FARO uses its small reader.
RUN python -m faro.get_model || echo "no language model: small reader only"
ENV FARO_DB=/data/faro.db
RUN mkdir -p /data
ENV PORT=8080
EXPOSE 8080
# Maritime sets PORT itself. One process on purpose: the queue has a single worker.
CMD ["sh", "-c", "exec uvicorn faro.web:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips '*'"]
