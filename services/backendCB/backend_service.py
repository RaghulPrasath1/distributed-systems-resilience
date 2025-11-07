from flask import Flask, jsonify
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

request_count = 0

@app.route('/api/data', methods=['GET'])
def get_data():
    global request_count
    request_count += 1
    
    logger.info(f"Request #{request_count} received")
    
    # First 5 requests fail (trigger circuit open)
    # Request 6 also fails (half-open recovery fails)
    # Requests 7+ succeed (after second timeout)
    if request_count <= 6:
        logger.info(f"Request #{request_count}: Returning 500")
        return jsonify({"error": "Internal server error", "request_num": request_count}), 500
    else:
        logger.info(f"Request #{request_count}: Returning SUCCESS")
        return jsonify({
            "data": "Backend is healthy!",
            "timestamp": time.time(),
            "status": "success",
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

@app.route('/status', methods=['GET'])
def status():
    return jsonify({
        "request_count": request_count
    }), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)