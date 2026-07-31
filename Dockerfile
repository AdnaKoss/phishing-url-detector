FROM python:3.12-slim

WORKDIR /app

# System deps: none required beyond what pip installs (whois/dns are pure-Python).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/ ./api/
COPY features/ ./features/
COPY model/ ./model/
COPY frontend/ ./frontend/
COPY run.py .

# model/artifacts/random_forest_model.pkl is committed to the repo, so the
# image is ready to serve predictions immediately with no training step.

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
