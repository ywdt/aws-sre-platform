FROM python:3.13.11-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001
CMD ["uvicorn","api.main:app","--host","0.0.0.0","--port","8080","--timeout-graceful-shutdown","15"]
