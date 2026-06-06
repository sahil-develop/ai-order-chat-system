from flask import Flask

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-in-production"


@app.get("/health")
def health():
    return {"status": "ok", "service": "customer-service-api"}


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
