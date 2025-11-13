import streamlit as st
from pymongo import MongoClient
from datetime import datetime
import pandas as pd
import bcrypt


# ----------------- Helpers: MongoDB -----------------


def get_db():
conn_str = st.secrets["mongo"]["connection_string"]
db_name = st.secrets["mongo"]["database"]
client = MongoClient(conn_str)
return client[db_name]


# initialize db and collections
db = get_db()
users_col = db["users"] # stores: {username, password_hash, role}
products_col = db["products"] # stores: {name, price, created_at}
orders_col = db["orders"] # stores: {username, items:list, total, date}


# ----------------- Security: password hashing -----------------


def hash_password(password: str) -> bytes:
return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def check_password(password: str, pw_hash: bytes) -> bool:
return bcrypt.checkpw(password.encode(), pw_hash)


# ----------------- Session utilities -----------------


if "auth" not in st.session_state:
st.session_state.auth = {"logged_in": False, "username": None, "role": None}


if "cart" not in st.session_state:
st.session_state.cart = [] # each item: {name, price, qty}


# ----------------- Admin functions -----------------


def admin_create_user(username: str, password: str, role: str = "user") -> tuple:
if users_col.find_one({"username": username}):
return False, "Username already exists"
pw_hash = hash_password(password)
users_col.insert_one({"username": username, "password_hash": pw_hash, "role": role})
return True, "User created"


def admin_create_product(name: str, price: float) -> tuple:
if products_col.find_one({"name": name}):
return False, "Product already exists"
products_col.insert_one({"name": name, "price": float(price), "created_at": datetime.utcnow()})
return True, "Product created"


# ----------------- User / Order functions -----------------


def authenticate_user(username: str, password: str):
user = users_col.find_one({"username": username})
if not user:
return None
try:
pw_hash = user["password_hash"]
except KeyError:
return None
if check_password(password, pw_hash):
return {"username": user["username"], "role": user.get("role", "user")}
return None


def place_order(username: str, cart_items: list) -> tuple:
if not cart_items:
return False, "Cart is empty"
total = sum(item["price"] * item["qty"] for item in cart_items)
order = {
"username": username,
"items": cart_items,
"total": float(total),