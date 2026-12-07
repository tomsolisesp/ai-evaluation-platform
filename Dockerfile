FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m app && mkdir /data && chown app:app /data
COPY . .
USER app
ENV EVALUATION_DB=/data/runs.sqlite3
EXPOSE 8000
CMD ["uvicorn","evaluation.api:app","--host","0.0.0.0","--port","8000"]
