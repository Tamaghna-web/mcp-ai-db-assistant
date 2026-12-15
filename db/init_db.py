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
            CREATE TABLE IF NOT EXISTS teachers (
                teacher_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                subject TEXT NOT NULL,
                department TEXT NOT NULL,
                city TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                branch TEXT NOT NULL,
                semester INTEGER NOT NULL,
                mentor_teacher_id INTEGER,
                city TEXT NOT NULL,
                FOREIGN KEY (mentor_teacher_id) REFERENCES teachers(teacher_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS roll_numbers (
                roll_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL UNIQUE,
                roll_number TEXT NOT NULL UNIQUE,
                academic_year TEXT NOT NULL,
                section TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students(student_id)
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
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO teachers
            (full_name, email, subject, department, city)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                ("Prof. Subhashis Roy", "subhashis.roy@uem.edu.in", "Database Management Systems", "CSE", "Kolkata"),
                ("Prof. Debashis Das", "debashis.das@uem.edu.in", "Operating Systems", "CSE", "Kolkata"),
                ("Prof. Anindita Sen", "anindita.sen@uem.edu.in", "Machine Learning", "AI & DS", "Kolkata"),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO students
            (full_name, email, branch, semester, mentor_teacher_id, city)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                ("Aarav Chatterjee", "aarav.chatterjee@uem.edu.in", "CSE", 5, 1, "Kolkata"),
                ("Diya Mukherjee", "diya.mukherjee@uem.edu.in", "CSE", 5, 2, "Howrah"),
                ("Sourav Banerjee", "sourav.banerjee@uem.edu.in", "AI & DS", 5, 3, "Kolkata"),
            ],
        )

        cur.executemany(
            """
            INSERT OR IGNORE INTO roll_numbers
            (student_id, roll_number, academic_year, section)
            VALUES (?, ?, ?, ?)
            """,
            [
                (1, "CSE-2026-001", "2026-2027", "A"),
                (2, "CSE-2026-002", "2026-2027", "A"),
                (3, "AIDS-2026-003", "2026-2027", "B"),
            ],
        )

        conn.commit()
    finally:
        conn.close()
    return target_path


if __name__ == "__main__":
    print("Database initialized at:", init_database())