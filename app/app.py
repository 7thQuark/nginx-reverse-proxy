from flask import Flask, jsonify, request

app = Flask(__name__)


@app.route("/")
def home():
    return "Hello from Flask, served through Nginx."


@app.route("/info")
def info():
    # Shows what Flask sees: the headers Nginx forwarded.
    return jsonify(
        client_ip=request.headers.get("X-Real-IP"),
        forwarded_for=request.headers.get("X-Forwarded-For"),
        forwarded_proto=request.headers.get("X-Forwarded-Proto"),
        host=request.headers.get("Host"),
    )
