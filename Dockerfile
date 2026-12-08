FROM mcr.microsoft.com/playwright/python:v1.55.0-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DIARY_UI__HEADLESS=true

WORKDIR /app
COPY . .
RUN pip install --no-cache-dir ".[ui]"

ENTRYPOINT ["pytest"]
CMD ["tests/api", "tests/test_assertions.py", "tests/test_contract_sync.py", "--env", "dev", "--mode", "mock"]
