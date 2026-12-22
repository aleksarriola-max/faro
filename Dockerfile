FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY faro faro
ENV FARO_DB=/data/faro.db
RUN mkdir -p /data
EXPOSE 8080
CMD ["uvicorn", "faro.web:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips", "*"]
