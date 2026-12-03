FROM python:3.12-slim

WORKDIR /app

# не створювати .pyc і одразу виводити логи
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    DB_PATH=/app/data/shop.db

# спочатку лише залежності - цей шар кешується, поки requirements.txt не змінився
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py auth.py database.py nbu.py stats.py ./

EXPOSE 8000

CMD ["python", "app.py"]
