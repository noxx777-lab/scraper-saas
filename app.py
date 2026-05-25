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


@app.route("/api/create-checkout", methods=["POST"])
def create_checkout():
    """Create a Stripe checkout session. Requires STRIPE_SECRET_KEY env var."""
    import os
    stripe_key = os.getenv("STRIPE_SECRET_KEY", "")
    if not stripe_key:
        return jsonify({
            "error": "Payment processing not configured yet.",
            "message": "Stripe keys pending — contact us for early access.",
        }), 503

    try:
        import stripe
        stripe.api_key = stripe_key
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[{
                "price_data": {
                    "currency": "eur",
                    "product_data": {"name": "WebExtract Pro"},
                    "unit_amount": 900,  # €9.00
                    "recurring": {"interval": "month"},
                },
                "quantity": 1,
            }],
            mode="subscription",
            success_url=request.host_url + "?success=1",
            cancel_url=request.host_url + "?canceled=1",
        )
        return jsonify({"url": session.url})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
