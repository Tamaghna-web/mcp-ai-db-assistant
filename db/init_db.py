import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "company.db"

def get_db_path() -> Path:
    env_path = os.getenv("DB_PATH")
    if env_path:
        path = Path(env_path)
        return path if path.is_absolute() else Path.cwd() / path
    return DEFAULT_DB_PATH

def init_database(db_path: Path | None = None) -> Path:
    target_path = db_path or get_db_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target_path)
    try:
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS employees (emp_id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, department TEXT NOT NULL, role TEXT NOT NULL, salary_inr INTEGER NOT NULL, hire_date TEXT NOT NULL, city TEXT NOT NULL)")
        cur.execute("CREATE TABLE IF NOT EXISTS products (product_id INTEGER PRIMARY KEY AUTOINCREMENT, sku TEXT NOT NULL UNIQUE, name TEXT NOT NULL, category TEXT NOT NULL, unit_price_inr INTEGER NOT NULL, stock_qty INTEGER NOT NULL, reorder_level INTEGER NOT NULL DEFAULT 15)")
        cur.execute("CREATE TABLE IF NOT EXISTS sales (sale_id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL, emp_id INTEGER NOT NULL, quantity INTEGER NOT NULL, total_amount_inr INTEGER NOT NULL, sale_date TEXT NOT NULL, region TEXT NOT NULL)")
        cur.executemany("INSERT OR IGNORE INTO employees (full_name, email, department, role, salary_inr, hire_date, city) VALUES (?, ?, ?, ?, ?, ?, ?)", [
            ("Ananya Sen", "ananya.sen@company.in", "IT", "Senior Cloud Engineer", 145000, "2022-04-11", "Kolkata"),
            ("Rohan Kulkarni", "rohan.kulkarni@company.in", "IT", "Backend Developer", 112000, "2023-01-19", "Pune"),
            ("Meera Nair", "meera.nair@company.in", "IT", "Data Platform Engineer", 128000, "2022-09-05", "Bengaluru"),
            ("Siddharth Verma", "siddharth.verma@company.in", "Sales", "Enterprise Account Lead", 105000, "2021-11-15", "Delhi NCR"),
            ("Priya Chatterjee", "priya.chatterjee@company.in", "Sales", "Regional Sales Manager", 120000, "2022-02-01", "Kolkata"),
            ("Karthik Iyer", "karthik.iyer@company.in", "Inventory", "Supply Chain Analyst", 88000, "2023-06-12", "Chennai"),
            ("Neha Deshmukh", "neha.deshmukh@company.in", "HR", "People Operations Partner", 92000, "2023-03-27", "Mumbai"),
            ("Arjun Malhotra", "arjun.malhotra@company.in", "Finance", "Financial Controller", 135000, "2021-07-08", "Gurugram"),
        ])
        cur.executemany("INSERT OR IGNORE INTO products (sku, name, category, unit_price_inr, stock_qty, reorder_level) VALUES (?, ?, ?, ?, ?, ?)", [
            ("SKU-LAP-01", "ProBook 14 Laptop", "Electronics", 68000, 42, 15),
            ("SKU-MON-02", "UltraSharp 27 Monitor", "Electronics", 24500, 9, 12),
            ("SKU-KEY-03", "Mechanical KeyBoard TKL", "Accessories", 5400, 65, 20),
            ("SKU-DOC-04", "USB-C Thunderbolt Dock", "Accessories", 11200, 7, 10),
            ("SKU-CHR-05", "Ergonomic Mesh Chair", "Office Furniture", 16500, 18, 8),
            ("SKU-DSK-06", "Sit-Stand Dual Desk", "Office Furniture", 29000, 4, 6),
        ])
        cur.executemany("INSERT OR IGNORE INTO sales (product_id, emp_id, quantity, total_amount_inr, sale_date, region) VALUES (?, ?, ?, ?, ?, ?)", [
            (1, 4, 3, 204000, "2026-10-04", "North"),
            (2, 5, 2, 49000, "2026-10-12", "East"),
            (3, 4, 10, 54000, "2026-10-18", "North"),
            (4, 5, 5, 56000, "2026-11-02", "East"),
            (1, 5, 4, 272000, "2026-11-14", "East"),
            (5, 4, 2, 33000, "2026-11-21", "North"),
            (2, 4, 4, 98000, "2026-12-03", "North"),
            (6, 5, 2, 58000, "2026-12-09", "East"),
        ])
        conn.commit()
    finally:
        conn.close()
    return target_path

if __name__ == "__main__":
    print("Database initialized at:", init_database())