FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/app/runtime
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY khata ./khata
COPY web ./web
RUN useradd --create-home khata && mkdir -p /app/runtime && chown khata /app/runtime
USER khata
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/healthz')" || exit 1
CMD ["uvicorn", "khata.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
