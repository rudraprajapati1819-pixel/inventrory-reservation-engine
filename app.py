from flask import Flask, jsonify, request
import inventory

app = Flask(__name__)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Inventory Reservation Engine API is running!"
    })


@app.route("/inventory", methods=["GET"])
def get_inventory():

    conn = inventory.sqlite3.connect(inventory.DB_NAME)

    try:
        rows = conn.execute("""
            SELECT product_id, product_name,
                   total_stock, reserved_stock
            FROM inventory
        """).fetchall()

        products = []

        for row in rows:
            products.append({
                "product_id": row[0],
                "product_name": row[1],
                "total_stock": row[2],
                "reserved_stock": row[3],
                "available_stock": row[2] - row[3]
            })

        return jsonify(products)

    finally:
        conn.close()


@app.route("/reserve", methods=["POST"])
def reserve():

    data = request.get_json(silent=True) or {}

    order_id = data.get("order_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity")

    if not order_id or not product_id or quantity is None:
        return jsonify({
            "error": "order_id, product_id and quantity are required"
        }), 400

    if isinstance(quantity, bool) or not isinstance(quantity, int):
        return jsonify({"error": "Quantity must be an integer"}), 400

    result = inventory.reserve_stock(
        order_id, product_id, quantity
    )

    if result:
        return jsonify({
            "message": "Stock reserved successfully!",
            "order_id": order_id
        }), 201

    return jsonify({
        "error": "Reservation failed. Check stock or order details."
    }), 400


@app.route("/confirm", methods=["POST"])
def confirm():

    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")

    if not order_id:
        return jsonify({"error": "order_id is required"}), 400

    result = inventory.confirm_order(order_id)

    if result:
        return jsonify({
            "message": "Order confirmed successfully!",
            "order_id": order_id
        })

    return jsonify({
        "error": "Order confirmation failed"
    }), 400


@app.route("/cancel", methods=["POST"])
def cancel():

    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")

    if not order_id:
        return jsonify({"error": "order_id is required"}), 400

    result = inventory.cancel_reservation(order_id)

    if result:
        return jsonify({
            "message": "Reservation cancelled successfully!",
            "order_id": order_id
        })

    return jsonify({
        "error": "Cancellation failed"
    }), 400


if __name__ == "__main__":
    inventory.create_database()
    app.run(debug=True) 