from flask import Flask
from flask_restx import Api

from routes.stores import ns as stores_ns
from routes.inventory import ns as inventory_ns
from routes.orders import ns as orders_ns

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-in-production"

api = Api(
    app,
    version="1.0",
    title="Multi-Tenant Customer Service API",
    description="AI-powered customer service platform.",
    doc="/swagger",
    prefix="",
)

api.add_namespace(stores_ns)
api.add_namespace(inventory_ns)
api.add_namespace(orders_ns)


@app.get("/health")
def health():
    return {"status": "ok", "service": "customer-service-api"}


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
