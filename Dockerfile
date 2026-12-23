FROM python:3.12-slim
WORKDIR /app
COPY django_app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY django_app/ .
USER nobody
CMD ["gunicorn", "config.wsgi", "-b", "0.0.0.0:8000", "--workers", "3", "--worker-tmp-dir", "/tmp"]
