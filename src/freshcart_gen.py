"""FreshCart data generator.

Writes raw files for a fictional online grocery store. The data is messy on
purpose so that every episode has something to fix.

Runs anywhere with plain Python (no Spark needed):

    Laptop:      python project/generate_freshcart.py --out data/raw --batch 1
    Databricks:  paste this file into a notebook cell, then call
                 generate_batch("/Volumes/<catalog>/<schema>/<volume>", batch_id=1)

Each call adds one new orders file, which is what Auto Loader, COPY INTO and
file-arrival triggers need. The same batch_id always produces the same data.

Built-in problems:
  orders     JSON lines, nested `items` array, ~3% duplicate rows, and one
             customer (id 1) who places about 40% of all orders (data skew).
             From batch 3 onward a new `coupon_code` field appears
             (schema evolution).
  customers  CSV with missing emails, mixed-case emails, stray spaces, and
             signup dates in three different text formats.
  products   CSV, small and clean (a good broadcast-join candidate).
"""

import argparse
import csv
import json
import os
import random
from datetime import datetime, timedelta

N_CUSTOMERS = 500
NEW_COLUMN_FROM_BATCH = 3
SKEWED_CUSTOMER_ID = 1
SKEW_SHARE = 0.40
DUPLICATE_SHARE = 0.03

PRODUCTS = [
    (101, "Bananas", "Produce", 0.59),
    (102, "Avocado", "Produce", 1.49),
    (103, "Baby Spinach", "Produce", 3.29),
    (104, "Whole Milk 2L", "Dairy", 4.19),
    (105, "Greek Yogurt", "Dairy", 5.49),
    (106, "Cheddar Cheese", "Dairy", 6.99),
    (107, "Sourdough Loaf", "Bakery", 4.79),
    (108, "Bagels 6pk", "Bakery", 3.99),
    (109, "Chicken Breast 1kg", "Meat", 12.99),
    (110, "Ground Beef 500g", "Meat", 7.49),
    (111, "Pasta 500g", "Pantry", 1.99),
    (112, "Tomato Sauce", "Pantry", 2.49),
    (113, "Olive Oil 1L", "Pantry", 11.99),
    (114, "Coffee Beans 340g", "Pantry", 13.49),
    (115, "Orange Juice 1.5L", "Beverages", 4.49),
    (116, "Sparkling Water 12pk", "Beverages", 5.99),
    (117, "Frozen Pizza", "Frozen", 6.49),
    (118, "Ice Cream 1L", "Frozen", 5.79),
    (119, "Dish Soap", "Household", 3.49),
    (120, "Paper Towels 6pk", "Household", 8.99),
]

FIRST_NAMES = ["Ava", "Liam", "Noah", "Maya", "Omar", "Priya", "Chen", "Sofia",
               "Lucas", "Amara", "Ethan", "Zara", "Mateo", "Nina", "Arjun", "Leila"]
LAST_NAMES = ["Singh", "Tremblay", "Nguyen", "Garcia", "Okafor", "Kim", "Rossi",
              "Patel", "Martin", "Haddad", "Wilson", "Kowalski", "Li", "Brown"]
CITIES = ["Toronto", "Montreal", "Vancouver", "Calgary", "Ottawa", "Halifax"]
STATUSES = ["placed", "delivered", "delivered", "delivered", "cancelled"]
COUPONS = [None, None, None, "WELCOME10", "FRESH5", "FREESHIP"]
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y"]


def _write_products(out_dir):
    path = os.path.join(out_dir, "products", "products.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "product_name", "category", "unit_price"])
        writer.writerows(PRODUCTS)
    return path


def _write_customers(out_dir):
    rng = random.Random(42)  # fixed seed: the customer list never changes
    path = os.path.join(out_dir, "customers", "customers.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    start = datetime(2024, 1, 1)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["customer_id", "full_name", "email", "city", "signup_date"])
        for customer_id in range(1, N_CUSTOMERS + 1):
            first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
            email = f"{first}.{last}{customer_id}@example.com".lower()
            roll = rng.random()
            if roll < 0.08:
                email = ""                      # missing value
            elif roll < 0.20:
                email = email.upper()           # inconsistent case
            elif roll < 0.28:
                email = f"  {email} "           # stray spaces
            city = rng.choice(CITIES)
            if rng.random() < 0.10:
                city = city.lower()             # "toronto" vs "Toronto"
            signup = start + timedelta(days=rng.randint(0, 900))
            signup_text = signup.strftime(rng.choice(DATE_FORMATS))
            writer.writerow([customer_id, f"{first} {last}", email, city, signup_text])
    return path


def _make_order(rng, order_id, batch_id, order_time):
    if rng.random() < SKEW_SHARE:
        customer_id = SKEWED_CUSTOMER_ID
    else:
        customer_id = rng.randint(2, N_CUSTOMERS)
    items = []
    for product in rng.sample(PRODUCTS, k=rng.randint(1, 5)):
        items.append({
            "product_id": product[0],
            "quantity": rng.randint(1, 4),
            "unit_price": product[3],
        })
    order = {
        "order_id": order_id,
        "customer_id": customer_id,
        "order_ts": order_time.strftime("%Y-%m-%dT%H:%M:%S"),
        "status": rng.choice(STATUSES),
        "delivery": {"city": rng.choice(CITIES), "express": rng.random() < 0.25},
        "items": items,
    }
    if batch_id >= NEW_COLUMN_FROM_BATCH:
        order["coupon_code"] = rng.choice(COUPONS)
    return order


def generate_batch(out_dir, batch_id=1, n_orders=200):
    """Write one batch of raw files under out_dir and return the paths written."""
    if batch_id < 1:
        raise ValueError("batch_id starts at 1")
    rng = random.Random(batch_id)
    written = []

    # Reference data is written once and left alone after that.
    if not os.path.exists(os.path.join(out_dir, "products", "products.csv")):
        written.append(_write_products(out_dir))
    if not os.path.exists(os.path.join(out_dir, "customers", "customers.csv")):
        written.append(_write_customers(out_dir))

    first_order_id = (batch_id - 1) * n_orders + 1
    batch_day = datetime(2026, 11, 1) + timedelta(days=batch_id - 1)
    orders = []
    for i in range(n_orders):
        order_time = batch_day + timedelta(seconds=rng.randint(0, 86399))
        orders.append(_make_order(rng, first_order_id + i, batch_id, order_time))

    # Exact duplicate rows, as if the source system sent some orders twice.
    duplicates = rng.sample(orders, k=max(1, int(n_orders * DUPLICATE_SHARE)))
    orders.extend(duplicates)
    rng.shuffle(orders)

    path = os.path.join(out_dir, "orders", f"orders_batch_{batch_id:03d}.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for order in orders:
            f.write(json.dumps(order) + "\n")
    written.append(path)
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate FreshCart raw files.")
    parser.add_argument("--out", default="data/raw", help="output folder")
    parser.add_argument("--batch", type=int, default=1, help="batch number (1, 2, 3...)")
    parser.add_argument("--orders", type=int, default=200, help="orders per batch")
    args = parser.parse_args()
    for written_path in generate_batch(args.out, args.batch, args.orders):
        print("wrote", written_path)
