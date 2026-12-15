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
        cur.execute("PRAGMA foreign_keys = ON;")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                department TEXT NOT NULL,
                role TEXT NOT NULL,
                salary_inr INTEGER NOT NULL,
                hire_date TEXT NOT NULL,
                city TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit_price_inr INTEGER NOT NULL,
                stock_qty INTEGER NOT NULL,
                reorder_level INTEGER NOT NULL DEFAULT 15
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                emp_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                total_amount_inr INTEGER NOT NULL,
                sale_date TEXT NOT NULL,
                region TEXT NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(product_id),
                FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS departments (
                dept_id INTEGER PRIMARY KEY AUTOINCREMENT,
                dept_name TEXT NOT NULL UNIQUE,
                location TEXT NOT NULL,
                monthly_budget_inr INTEGER NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                project_id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_name TEXT NOT NULL UNIQUE,
                lead_emp_id INTEGER NOT NULL,
                budget_inr INTEGER NOT NULL,
                status TEXT NOT NULL,
                start_date TEXT NOT NULL,
                FOREIGN KEY (lead_emp_id) REFERENCES employees(emp_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS suppliers (
                supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
                supplier_name TEXT NOT NULL UNIQUE,
                city TEXT NOT NULL,
                contact_email TEXT NOT NULL UNIQUE,
                rating REAL NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS purchase_orders (
                po_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                supplier_id INTEGER NOT NULL,
                order_qty INTEGER NOT NULL,
                total_cost_inr INTEGER NOT NULL,
                order_date TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(product_id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS attendance_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                emp_id INTEGER NOT NULL,
                log_date TEXT NOT NULL,
                work_mode TEXT NOT NULL,
                hours_worked REAL NOT NULL,
                UNIQUE (emp_id, log_date),
                FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS training_courses (
                course_id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_title TEXT NOT NULL UNIQUE,
                emp_id INTEGER NOT NULL,
                provider TEXT NOT NULL,
                cost_inr INTEGER NOT NULL,
                completion_status TEXT NOT NULL,
                FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
            )
        """)

        cur.executemany(
            """
            INSERT OR IGNORE INTO employees
            (full_name, email, department, role, salary_inr, hire_date, city)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("Ananya Sen", "ananya.sen@company.in", "IT", "Senior Cloud Engineer", 145000, "2022-04-11", "Kolkata"),
                ("Rohan Kulkarni", "rohan.kulkarni@company.in", "IT", "Backend Developer", 112000, "2023-01-19", "Pune"),
                ("Meera Nair", "meera.nair@company.in", "IT", "Data Platform Engineer", 128000, "2022-09-05", "Bengaluru"),
                ("Siddharth Verma", "siddharth.verma@company.in", "Sales", "Enterprise Account Lead", 105000, "2021-11-15", "Delhi NCR"),
                ("Priya Chatterjee", "priya.chatterjee@company.in", "Sales", "Regional Sales Manager", 120000, "2022-02-01", "Kolkata"),
                ("Karthik Iyer", "karthik.iyer@company.in", "Inventory", "Supply Chain Analyst", 88000, "2023-06-12", "Chennai"),
                ("Neha Deshmukh", "neha.deshmukh@company.in", "HR", "People Operations Partner", 92000, "2023-03-27", "Mumbai"),
                ("Arjun Malhotra", "arjun.malhotra@company.in", "Finance", "Financial Controller", 135000, "2021-07-08", "Gurugram"),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO products
            (sku, name, category, unit_price_inr, stock_qty, reorder_level)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                ("SKU-LAP-01", "ProBook 14 Laptop", "Electronics", 68000, 42, 15),
                ("SKU-MON-02", "UltraSharp 27 Monitor", "Electronics", 24500, 9, 12),
                ("SKU-KEY-03", "Mechanical KeyBoard TKL", "Accessories", 5400, 65, 20),
                ("SKU-DOC-04", "USB-C Thunderbolt Dock", "Accessories", 11200, 7, 10),
                ("SKU-CHR-05", "Ergonomic Mesh Chair", "Office Furniture", 16500, 18, 8),
                ("SKU-DSK-06", "Sit-Stand Dual Desk", "Office Furniture", 29000, 4, 6),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO sales
            (product_id, emp_id, quantity, total_amount_inr, sale_date, region)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (1, 4, 3, 204000, "2026-10-04", "North"),
                (2, 5, 2, 49000, "2026-10-12", "East"),
                (3, 4, 10, 54000, "2026-10-18", "North"),
                (4, 5, 5, 56000, "2026-11-02", "East"),
                (1, 5, 4, 272000, "2026-11-14", "East"),
                (5, 4, 2, 33000, "2026-11-21", "North"),
                (2, 4, 4, 98000, "2026-12-03", "North"),
                (6, 5, 2, 58000, "2026-12-09", "East"),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO departments
            (dept_name, location, monthly_budget_inr)
            VALUES (?, ?, ?)
            """,
            [
                ("IT", "Kolkata", 550000),
                ("Sales", "Delhi NCR", 400000),
                ("Inventory", "Chennai", 250000),
                ("HR", "Mumbai", 180000),
                ("Finance", "Gurugram", 220000),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO projects
            (project_name, lead_emp_id, budget_inr, status, start_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                ("Cloud Migration", 1, 850000, "Active", "2026-08-01"),
                ("Data Lakehouse", 3, 620000, "Active", "2026-09-15"),
                ("Enterprise CRM Rollout", 4, 480000, "Completed", "2026-06-10"),
                ("Warehouse Automation", 6, 730000, "On Hold", "2026-10-05"),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO suppliers
            (supplier_name, city, contact_email, rating)
            VALUES (?, ?, ?, ?)
            """,
            [
                ("Apex Tech Distributors", "Bengaluru", "orders@apextech.in", 4.7),
                ("Bharat Office Systems", "Mumbai", "sales@bharatoffice.in", 4.5),
                ("Eastern Peripherals Co.", "Kolkata", "supply@easternperipherals.in", 4.3),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO purchase_orders
            (product_id, supplier_id, order_qty, total_cost_inr, order_date, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (2, 1, 15, 367500, "2026-12-05", "Pending"),
                (4, 3, 20, 224000, "2026-12-08", "Approved"),
                (6, 2, 10, 290000, "2026-12-10", "Pending"),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO attendance_logs
            (emp_id, log_date, work_mode, hours_worked)
            VALUES (?, ?, ?, ?)
            """,
            [
                (1, "2026-12-14", "Remote", 8.0),
                (2, "2026-12-14", "Office", 8.5),
                (3, "2026-12-14", "Remote", 7.5),
                (4, "2026-12-14", "Office", 9.0),
                (5, "2026-12-14", "Leave", 0.0),
                (6, "2026-12-14", "Office", 8.0),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO training_courses
            (course_title, emp_id, provider, cost_inr, completion_status)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                ("Kubernetes Security Fundamentals", 1, "Cloud Academy", 24000, "Completed"),
                ("Applied Machine Learning Systems", 3, "Coursera", 18500, "In Progress"),
                ("B2B Consultative Selling", 4, "Sales Guild", 15000, "Completed"),
            ],
        )

        conn.commit()
    finally:
        conn.close()
    return target_path


if __name__ == "__main__":
    print("Database initialized at:", init_database())