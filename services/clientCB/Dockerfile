FROM python:3.11-slim

WORKDIR /app

COPY requirements-client.txt .
RUN pip install --no-cache-dir -r requirements-client.txt

COPY client_service.py .

EXPOSE 8081

CMD ["python", "client_service.py"]