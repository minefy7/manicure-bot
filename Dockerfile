# Образ для запуска Telegram-бота на Fly.io / любом Docker-хостинге.
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Переменные BOT_TOKEN, ADMIN_IDS и т.д. задайте в панели Fly (Secrets) или через fly secrets set
CMD ["python", "main.py"]
