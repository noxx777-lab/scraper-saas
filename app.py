"""Flask API + web UI for the URL extraction micro-SaaS."""

import json
from flask import Flask, request, jsonify, render_template, send_from_directory
from extractor import extract

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/extract", methods=["POST"])
def api_extract():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()

    if not url:
        return jsonify({"error": "URL is required"}), 400

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    result = extract(url)
    return jsonify(result.to_dict())


@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
