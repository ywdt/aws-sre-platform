FROM python:3.13.18-slim-trixie

# Apply Debian fixes released after the Python image was published.
RUN apt-get update --error-on=any \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --with-new-pkgs --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check
COPY . .
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001
CMD ["uvicorn","api.main:app","--host","0.0.0.0","--port","8080","--timeout-graceful-shutdown","15"]
