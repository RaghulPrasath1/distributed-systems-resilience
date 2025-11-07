from flask import Flask, jsonify
import random
import time

app = Flask(__name__)

@app.route('/api/data', methods=['GET'])
def get_data():
    failure_rate = 0.8
    
    if random.random() < failure_rate:
        if random.random() < 0.7:
            return jsonify({"error": "Internal server error"}), 500
        else:
            time.sleep(15)  # Timeout
            return jsonify({"data": "Too slow"}), 200
    
    return jsonify({
        "data": "Hello from Backend!",
        "timestamp": time.time(),
        "status": "success"
    }), 200

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)