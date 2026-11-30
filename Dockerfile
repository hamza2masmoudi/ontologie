FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml requirements.lock README.md ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.lock

COPY src/ ./src/
COPY ontology/ ./ontology/
COPY config/ ./config/
COPY web/ ./web/
COPY docs/ ./docs/

RUN pip install --no-cache-dir --no-deps -e .

EXPOSE 8000

CMD ["uvicorn", "cartographe.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
