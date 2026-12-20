FROM python:3.12-slim

WORKDIR /app
# No third-party dependencies: standard library only.
COPY pipeline/ pipeline/
COPY dashboard/ dashboard/
COPY sql/ sql/
COPY scripts/ scripts/
COPY data/sample/ data/sample/
COPY server.py .

RUN useradd --create-home app && mkdir -p data && chown -R app:app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
# Build the warehouse, then serve the dashboard.
CMD ["sh", "-c", "python -m pipeline.run && python server.py"]
