# Inventory Reservation Engine

## 1. Project Overview

The Inventory Reservation Engine is a Python-based application designed to manage product inventory and stock reservations.

It provides functionality to reserve products, cancel reservations, confirm orders, and release stock from expired reservations.

The project uses Flask for API development and SQLite for database management.

## 2. Technologies Used

- Python
- Flask
- SQLite
- Postman
- Visual Studio Code
- Git and GitHub

## 3. Key Features

- **Stock Reservation:** Reserve available product stock for an order.
- **Reservation Cancellation:** Cancel an active reservation and release reserved stock.
- **Order Confirmation:** Confirm an active reservation and update inventory.
- **Expiry Management:** Identify expired reservations and release reserved stock.
- **Inventory Management:** View total, reserved, and available stock.
- **Database Management:** Store inventory and reservation information using SQLite.

## 4. Project Structure

```text
inventory-reservation-engine/
│
├── app.py
├── inventory.py
├── inventory.db
├── expiry_worker.py
├── day5_test.py
├── test_day7.py
├── test_inventory.py
├── test_concurrency.py
├── README.md
└── .gitignore
```

## 5. API Endpoints

| HTTP Method | Endpoint | Description |
|---|---|---|
| GET | /inventory | View inventory |
| POST | /reserve | Reserve stock |
| POST | /cancel | Cancel reservation |
| POST | /confirm | Confirm order |

## 6. Example API Requests

### A. Reserve Stock

**URL:** `http://127.0.0.1:5000/reserve`

**Method:** POST

**Request Body:**

```json
{
  "order_id": "ORD200",
  "product_id": "P101",
  "quantity": 5
}
```

**Successful Response:**

```json
{
  "message": "Stock reserved successfully!",
  "order_id": "ORD200"
}
```

### B. Cancel Reservation

**URL:** `http://127.0.0.1:5000/cancel`

**Method:** POST

**Request Body:**

```json
{
  "order_id": "ORD200"
}
```

**Successful Response:**

```json
{
  "message": "Reservation cancelled successfully!",
  "order_id": "ORD200"
}
```

### C. Confirm Order

**URL:** `http://127.0.0.1:5000/confirm`

**Method:** POST

**Request Body:**

```json
{
  "order_id": "ORD203"
}
```

**Successful Response:**

```json
{
  "message": "Order confirmed successfully!",
  "order_id": "ORD203"
}
```

## 7. Installation and Setup

### Prerequisites

- Python installed on your computer.
- Visual Studio Code.
- Postman for API testing.

### Installation Steps

1. Download or clone the project repository.
2. Open the project folder in Visual Studio Code.
3. Open the VS Code terminal.
4. Install Flask:

```bash
pip install flask
```

5. Run the application:

```bash
python app.py
```

6. The Flask server will start at:

`http://127.0.0.1:5000`

## 8. Database

SQLite is used as the database.

The database stores:

- Product information.
- Total stock.
- Reserved stock.
- Order details.
- Reservation status.
- Reservation expiry time.

## 9. Testing

The API endpoints have been tested using Postman.

The following operations have been successfully tested:

- Stock reservation.
- Reservation cancellation.
- Order confirmation.
- Expired reservation cleanup.

## 10. Future Improvements

- Develop a user-friendly web interface.
- Add user authentication.
- Generate inventory reports.
- Improve automated reservation expiry processing.
- Deploy the application to a cloud server.

## 11. Conclusion

The Inventory Reservation Engine demonstrates how Python, Flask, and SQLite can be used to build an inventory management and reservation system.

The project implements the main stock reservation, cancellation, confirmation, and expiry-management workflows.

## 12. Author

**Name:** [rudra prajapati]

**Project:** Inventory Reservation Engine