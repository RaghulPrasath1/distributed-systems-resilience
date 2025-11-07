from flask import Flask, jsonify
import time
import random
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration for simulating transient failures
request_count = 0
failure_mode = "rate_limit"  # Options: "rate_limit", "intermittent", "overload"

@app.route('/api/data', methods=['GET'])
def get_data():
    global request_count
    request_count += 1
    
    logger.info(f"Request #{request_count} received at {time.time():.2f}")
    
    if failure_mode == "rate_limit":
        # Simulate rate limiting: fail first 5 requests, then succeed
        if request_count <= 5:
            logger.warning(f"Request #{request_count}: Rate limit exceeded (429)")
            return jsonify({
                "error": "Too Many Requests",
                "message": "Rate limit exceeded. Please retry after some time.",
                "retry_after": 2,
                "request_num": request_count
            }), 429
        else:
            logger.info(f"Request #{request_count}: Success")
            return jsonify({
                "data": "Success! Rate limit cleared.",
                "timestamp": time.time(),
                "request_num": request_count
            }), 200
    
    elif failure_mode == "intermittent":
        # Simulate intermittent failures: 40% failure rate
        if random.random() < 0.4:
            logger.warning(f"Request #{request_count}: Intermittent 500 error")
            return jsonify({
                "error": "Internal Server Error",
                "message": "Temporary glitch. Please retry.",
                "request_num": request_count
            }), 500
        else:
            logger.info(f"Request #{request_count}: Success")
            return jsonify({
                "data": "Request successful!",
                "timestamp": time.time(),
                "request_num": request_count
            }), 200
    
    elif failure_mode == "overload":
        # Simulate server overload: 503 for first 8 requests
        if request_count <= 8:
            logger.warning(f"Request #{request_count}: Service unavailable (503)")
            return jsonify({
                "error": "Service Unavailable",
                "message": "Server is overloaded. Please retry.",
                "request_num": request_count
            }), 503
        else:
            logger.info(f"Request #{request_count}: Success")
            return jsonify({
                "data": "Service recovered from overload!",
                "timestamp": time.time(),
                "request_num": request_count
            }), 200

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200

@app.route('/reset', methods=['POST'])
def reset():
    global request_count
    old_count = request_count
    request_count = 0
    logger.info(f"Request counter reset from {old_count} to 0")
    return jsonify({
        "message": "Request counter reset",
        "old_count": old_count,
        "new_count": request_count
    }), 200

@app.route('/set-mode/<mode>', methods=['POST'])
def set_mode(mode):
    global failure_mode
    valid_modes = ["rate_limit", "intermittent", "overload"]
    if mode in valid_modes:
        failure_mode = mode
        logger.info(f"Failure mode changed to: {mode}")
        return jsonify({
            "message": f"Failure mode set to {mode}",
            "mode": failure_mode
        }), 200
    else:
        return jsonify({
            "error": "Invalid mode",
            "valid_modes": valid_modes
        }), 400

@app.route('/status', methods=['GET'])
def status():
    return jsonify({
        "request_count": request_count,
        "failure_mode": failure_mode
    }), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)