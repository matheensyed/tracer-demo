from flask import Flask, jsonify, request
import os
import socket
import time

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "v1")


@app.get("/")
def index():
    return jsonify(message="Hello from tracer-demo via CI/CD", version=VERSION, host=socket.gethostname())


@app.get("/health")
def health():
    return jsonify(status="ok"), 200


@app.post("/jobs")
def run_job():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "demo-trace")
    start = time.time()
    total = sum(i * i for i in range(100_000))
    return jsonify(job=name, result=total, seconds=round(time.time() - start, 4), host=socket.gethostname())
