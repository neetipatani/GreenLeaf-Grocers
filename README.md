# GreenLeaf Grocers – Inventory & Sales Management System

## Project Overview

GreenLeaf Grocers is a web-based Inventory and Sales Management System developed using Python and Flask. The application helps grocery store administrators manage products, suppliers, inventory and sales through a simple dashboard.

It also provides sales reports and analytics to support better business decisions.

## Technologies Used

- **Programming Language:** Python 3.12
- **Web Framework:** Flask
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript
- **Data Analysis:** Pandas
- **Charts and Visualization:** Plotly / Matplotlib
- **Testing:** Pytest

## Main Features

### 1. User Authentication
- User registration and login.
- Password hashing.
- Admin and cashier roles.
- Role-based access control.

### 2. Product Management
- Add new products.
- View product details.
- Edit product information.
- Delete products.
- Import and export products using CSV files.

### 3. Supplier Management
- Add suppliers.
- View supplier details.
- Update supplier information.
- Delete suppliers.

### 4. Inventory Management
- View available stock.
- Identify low-stock products.
- Monitor products nearing their expiry dates.

### 5. Sales and Billing
- Select products for billing.
- Add multiple products to a bill.
- Apply discounts.
- Calculate the final bill amount.
- Automatically update product stock after successful sales.

### 6. Reports and Analytics
- Daily sales reports.
- Monthly sales reports.
- Top-selling products.
- Category-wise sales analysis.
- Low-stock reports.
- Near-expiry product reports.
- Graphical data visualization.

## Project Folder Structure

```text
GreenLeaf_Grocers/
│
├── app.py
├── database.py
├── config.py
├── seed_data.py
├── requirements.txt
├── README.md
├── TESTING.md
│
├── models/
├── routes/
├── templates/
├── static/
├── tests/
├── utils/
│
└── greenleaf.db
```

## Installation and Setup

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Open the Project Folder

```bash
cd GreenLeaf_Grocers
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

For Windows:

```bash
venv\Scripts\activate
```

### Step 5: Install Required Packages

```bash
pip install -r requirements.txt
```

### Step 6: Initialize the Database

```bash
python database.py
```

### Step 7: Run the Application

```bash
python app.py
```

Open your browser and visit:

http://127.0.0.1:5000

Register an account and log in to access the application.

## Testing

The project uses Pytest for automated testing.

Run the tests using:

```bash
python -m pytest -v
```

**Latest test result:** 23 tests passed.

For more information, see [TESTING.md](TESTING.md).

## Project Objective

The main objective of GreenLeaf Grocers is to simplify grocery store operations by combining inventory management, supplier management, billing and sales analytics into one application.

## Author

Independent Project – Unified Mentor Course

## Project Status

Development and testing are in progress.