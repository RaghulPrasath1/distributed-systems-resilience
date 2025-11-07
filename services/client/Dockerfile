FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY client_service.py .

EXPOSE 8081

CMD ["python", "client_service.py"]