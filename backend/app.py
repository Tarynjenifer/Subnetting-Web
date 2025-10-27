# backend/app.py
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from vlsm import allocate_first_fit, summarize_cidrs, utilization_report
import os, json, datetime

app = Flask(__name__)
CORS(app)

SCENARIO_DIR = os.path.join(os.path.dirname(__file__), "scenarios")
os.makedirs(SCENARIO_DIR, exist_ok=True)

@app.route('/api/allocate', methods=['POST'])
def allocate():
    data = request.get_json()
    network = data.get('network')
    requirements = data.get('requirements')  # expected list of ints
    try:
        allocations = allocate_first_fit(network, requirements)
        util = utilization_report(network, allocations)
        summarized = summarize_cidrs([a["subnet"] for a in allocations])
        return jsonify({"success": True, "allocations": allocations, "utilization": util, "summary": summarized})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

@app.route('/api/save', methods=['POST'])
def save_scenario():
    data = request.get_json()
    name = data.get('name') or f"scenario_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    path = os.path.join(SCENARIO_DIR, f"{name}.json")
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return jsonify({"success": True, "path": path})

@app.route('/api/list', methods=['GET'])
def list_scenarios():
    files = [f for f in os.listdir(SCENARIO_DIR) if f.endswith(".json")]
    return jsonify({"success": True, "files": files})

@app.route('/api/load/<filename>', methods=['GET'])
def load_scenario(filename):
    safe = filename if filename.endswith(".json") else filename + ".json"
    path = os.path.join(SCENARIO_DIR, safe)
    if not os.path.exists(path):
        return jsonify({"success": False, "error": "File not found"}), 404
    with open(path) as f:
        data = json.load(f)
    return jsonify({"success": True, "data": data})

if __name__ == '__main__':
    app.run(port=5000, debug=True)
