FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --system shelfmate
USER shelfmate
EXPOSE 8000
# Threads keep /health and the probes answering while delayed requests are sleeping.
CMD ["sh", "-c", "python init_db.py && exec gunicorn -b 0.0.0.0:8000 -w 2 --threads 16 app:app"]
