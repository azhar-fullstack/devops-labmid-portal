FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    PORT=5000

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py pytest.ini ./
COPY templates ./templates
COPY static ./static
COPY tests ./tests

RUN mkdir -p /data

EXPOSE 5000

CMD ["python", "app.py"]
