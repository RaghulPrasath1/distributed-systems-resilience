from flask import Flask, jsonify
import requests
import time

app = Flask(__name__)

# This will be the Kubernetes service name
BACKEND_URL = "http://backend-service:8080/api/data"

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "message": "Client Service",
        "service": "client-service",
        "version": "v1",
        "endpoints": {
            "root": "/",
            "call_backend": "/call-backend",
            "health": "/health"
        }
    }), 200

@app.route('/call-backend', methods=['GET'])
def call_backend():
    try:
        start_time = time.time()

        response = requests.get(BACKEND_URL, timeout=10)
        
        elapsed_time = time.time() - start_time
        
        return jsonify({
            "backend_response": response.json(),
            "backend_status_code": response.status_code,
            "elapsed_time": elapsed_time,
            "client_status": "success"
        }), 200
        
    except requests.exceptions.Timeout:
        return jsonify({
            "error": "Backend timed out",
            "client_status": "timeout"
        }), 504
        
    except requests.exceptions.RequestException as e:
        return jsonify({
            "error": str(e),
            "client_status": "error"
        }), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)