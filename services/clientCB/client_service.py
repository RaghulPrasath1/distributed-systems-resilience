from flask import Flask, jsonify
import requests
import time
import pybreaker
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

BACKEND_URL = "http://backend-service-partb:8080/api/data"

circuit_breaker = pybreaker.CircuitBreaker(
    fail_max=5,
    reset_timeout=30,
    name="BackendServiceBreaker"
)

class CircuitBreakerListener(pybreaker.CircuitBreakerListener):
    def state_change(self, breaker, old_state, new_state):
        logger.info(f"Circuit Breaker: {old_state.name} -> {new_state.name}")

circuit_breaker.add_listener(CircuitBreakerListener())

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "message": "Client Service",
        "service": "client-service",
        "version": "v1"
    }), 200

@app.route('/call-backend', methods=['GET'])
def call_backend():
    try:
        start_time = time.time()
        response = circuit_breaker.call(make_backend_request)
        elapsed_time = time.time() - start_time
        
        return jsonify({
            "backend_response": response,
            "client_status": "success",
            "elapsed_time": elapsed_time
        }), 200
        
    except pybreaker.CircuitBreakerError:
        return jsonify({
            "error": "Circuit breaker is OPEN",
            "client_status": "circuit_open"
        }), 503
        
    except Exception as e:
        return jsonify({
            "error": str(e),
            "client_status": "error"
        }), 500

def make_backend_request():
    response = requests.get(BACKEND_URL, timeout=10)
    
    if response.status_code >= 500:
        raise Exception(f"Backend error: {response.status_code}")
    
    return response.json()

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)