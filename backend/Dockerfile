# Đóng gói backend thành container (docker-compose.yml gọi file này để build service `backend`)
FROM python:3.12-slim
WORKDIR /app
# Không sinh file .pyc, log ra ngay (không bị đệm) -> xem `docker logs` realtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app:/app/backend
# Copy requirements trước để Docker cache lớp cài thư viện (sửa code không phải cài lại)
# LibreOffice (không giao diện) + font có tiếng Việt: đổi báo cáo Word sang PDF (GET .../export?format=pdf)
RUN apt-get update && apt-get install -y --no-install-recommends libreoffice-writer-nogui fonts-liberation fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend /app/backend
COPY ai_engine /app/ai_engine
COPY data_pipeline/parser /app/data_pipeline/parser
COPY data_pipeline/ingest_supplemental_sources.py /app/data_pipeline/ingest_supplemental_sources.py
COPY data_pipeline/supplemental_sources/scrum59 /app/data_pipeline/supplemental_sources/scrum59
COPY evaluation/reports/scrum50/case_results.csv /app/evaluation/reports/scrum50/case_results.csv
COPY evaluation/reports/scrum50/evidence_diagnostics.csv /app/evaluation/reports/scrum50/evidence_diagnostics.csv
COPY evaluation/reports/scrum59/benchmark_api.py /app/evaluation/reports/scrum59/benchmark_api.py
WORKDIR /app/backend
EXPOSE 8000
# 0.0.0.0 để truy cập được từ ngoài container
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
