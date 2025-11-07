from flask import Flask, jsonify, request
import requests
import time
import random
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

BACKEND_URL = "http://backend-service-retry:8080/api/data"

# Retry configuration
RETRY_CONFIG = {
    'base_delay': 1,           # Initial delay in seconds
    'max_delay': 32,           # Maximum delay cap in seconds
    'max_attempts': 6,         # Maximum retry attempts
    'jitter_min': 0.5,         # Minimum jitter multiplier
    'jitter_max': 1.5,         # Maximum jitter multiplier
    'retryable_status': [429, 500, 503, 504]  # Retryable HTTP status codes
}

def calculate_delay_with_jitter(attempt, base_delay, max_delay, jitter_min, jitter_max):
    """Calculate exponential backoff delay with jitter"""
    exponential_delay = base_delay * (2 ** attempt)
    
    capped_delay = min(exponential_delay, max_delay)
    
    jitter_factor = random.uniform(jitter_min, jitter_max)
    actual_delay = capped_delay * jitter_factor
    
    return actual_delay

def retry_with_backoff(url, max_attempts, config):
    """
    Make HTTP request with exponential backoff and jitter
    Returns: (success, response_data, metadata)
    """
    attempt = 0
    start_time = time.time()
    attempts_log = []
    
    while attempt < max_attempts:
        try:
            attempt_start = time.time()
            logger.info(f"Attempt {attempt + 1}/{max_attempts} at {attempt_start:.2f}")
            
            # Make the request
            response = requests.get(url, timeout=10)
            
            attempt_duration = time.time() - attempt_start
            
            attempts_log.append({
                "attempt": attempt + 1,
                "status_code": response.status_code,
                "timestamp": attempt_start,
                "duration": attempt_duration
            })
            
            if response.status_code == 200:
                total_time = time.time() - start_time
                logger.info(f"Request succeeded on attempt {attempt + 1}")
                return True, response.json(), {
                    "total_attempts": attempt + 1,
                    "total_time": total_time,
                    "attempts_log": attempts_log
                }
            
            if response.status_code not in config['retryable_status']:
                logger.error(f"✗ Non-retryable error: {response.status_code}")
                return False, response.json(), {
                    "total_attempts": attempt + 1,
                    "total_time": time.time() - start_time,
                    "attempts_log": attempts_log,
                    "reason": "non_retryable_error"
                }
            
            if attempt < max_attempts - 1: 
                delay = calculate_delay_with_jitter(
                    attempt,
                    config['base_delay'],
                    config['max_delay'],
                    config['jitter_min'],
                    config['jitter_max']
                )
                logger.warning(
                    f"✗ Attempt {attempt + 1} failed with {response.status_code}. "
                    f"Retrying in {delay:.2f}s..."
                )
                time.sleep(delay)
            else:
                logger.error(f"✗ All {max_attempts} attempts exhausted")
            
            attempt += 1
            
        except requests.exceptions.Timeout:
            logger.warning(f"✗ Attempt {attempt + 1} timed out")
            attempts_log.append({
                "attempt": attempt + 1,
                "status_code": "timeout",
                "timestamp": time.time(),
                "duration": 10.0
            })
            
            if attempt < max_attempts - 1:
                delay = calculate_delay_with_jitter(
                    attempt,
                    config['base_delay'],
                    config['max_delay'],
                    config['jitter_min'],
                    config['jitter_max']
                )
                logger.warning(f"Retrying in {delay:.2f}s...")
                time.sleep(delay)
            
            attempt += 1
            
        except Exception as e:
            logger.error(f"✗ Unexpected error: {str(e)}")
            attempts_log.append({
                "attempt": attempt + 1,
                "error": str(e),
                "timestamp": time.time()
            })
            attempt += 1
    
    total_time = time.time() - start_time
    return False, None, {
        "total_attempts": max_attempts,
        "total_time": total_time,
        "attempts_log": attempts_log,
        "reason": "max_attempts_reached"
    }

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "message": "Client Service with Retry Logic",
        "service": "client-service-retry",
        "version": "v1"
    }), 200

@app.route('/call-backend', methods=['GET'])
def call_backend():
    """Call backend with retry logic"""
    use_retry = request.args.get('retry', 'true').lower() == 'true'
    
    if use_retry:
        success, data, metadata = retry_with_backoff(
            BACKEND_URL,
            RETRY_CONFIG['max_attempts'],
            RETRY_CONFIG
        )
        
        if success:
            return jsonify({
                "status": "success",
                "backend_response": data,
                "retry_metadata": metadata
            }), 200
        else:
            return jsonify({
                "status": "failed",
                "message": "Request failed after all retry attempts",
                "retry_metadata": metadata,
                "backend_response": data
            }), 503
    else:
        try:
            response = requests.get(BACKEND_URL, timeout=10)
            return jsonify({
                "status": "success" if response.status_code == 200 else "failed",
                "backend_response": response.json(),
                "retry_metadata": {"total_attempts": 1, "retry_enabled": False}
            }), response.status_code
        except Exception as e:
            return jsonify({
                "status": "error",
                "message": str(e)
            }), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200

@app.route('/config', methods=['GET'])
def get_config():
    """Return current retry configuration"""
    return jsonify(RETRY_CONFIG), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)