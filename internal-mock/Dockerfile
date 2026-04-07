FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY src /app/src
WORKDIR /app/src

EXPOSE 9090

CMD ["gunicorn", "--bind", "0.0.0.0:9090", "app:app"]
