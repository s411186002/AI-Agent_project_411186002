FROM docker.io/library/python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
WORKDIR /app
COPY coursepilot.py service.py server.py experiment.py ./
COPY baseline ./baseline
COPY data ./data
COPY tests ./tests
COPY web ./web
RUN mkdir /state && chown 10001:10001 /state
USER 10001:10001
ENV COURSEPILOT_DB=/state/coursepilot.sqlite3 COURSEPILOT_HOST=0.0.0.0
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=3)"
CMD ["python", "server.py"]
