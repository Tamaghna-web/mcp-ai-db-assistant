
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Callable

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "db" / "company.db"
FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM|BEGIN|COMMIT|ROLLBACK)\b",
    re.IGNORECASE,
)


class _FallbackServer:
    def __init__(self, name: str) -> None:
        self.name = name

    def tool(self) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            return fn
        return decorator

    def run(self, transport: str = "stdio") -> None:
        raise RuntimeError(f"MCP transport '{transport}' requires mcp SDK server runner.")


def _create_server(name: str) -> Any:
    try:
        from mcp.server.fastmcp import FastMCP
        return FastMCP(name)
    except ImportError:
        pass
    try:
        from mcp.server.mcpserver import MCPServer
        return MCPServer(name)
    except ImportError:
        return _FallbackServer(name)


mcp = _create_server("CompanyDatabaseServer")


def _resolve_db_path() -> Path:
    env_path = os.getenv("DB_PATH")
    if env_path:
        p = Path(env_path)
        return p if p.is_absolute() else Path.cwd() / p
    return DEFAULT_DB_PATH


def _query_readonly(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned.lower().startswith("select"):
        raise ValueError("Only read-only SELECT queries are permitted.")
    if FORBIDDEN_SQL.search(cleaned) or ";" in cleaned:
        raise ValueError("Forbidden or multiple SQL statements are not allowed.")
    db_path = _resolve_db_path()
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at {db_path}. Run db/init_db.py first.")
    conn = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.cursor()
        cur.execute(cleaned, params)
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


@mcp.tool()
def get_employees(
    department: str | None = None,
    name_search: str | None = None,
    city: str | None = None,
) -> str:
    """Search employee records by optional department, partial name, or city."""
    conds, params = [], []
    if department and department.strip():
        conds.append("LOWER(department) = LOWER(?)")
        params.append(department.strip())
    if name_search and name_search.strip():
        conds.append("LOWER(full_name) LIKE LOWER(?)")
        params.append(f"%{name_search.strip()}%")
    if city and city.strip():
        conds.append("LOWER(city) = LOWER(?)")
        params.append(city.strip())
    sql = "SELECT emp_id, full_name, email, department, role, salary_inr, hire_date, city FROM employees"
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    rows = _query_readonly(sql + " ORDER BY emp_id ASC", tuple(params))
    return json.dumps({"count": len(rows), "records": rows})


@mcp.tool()
def get_department_summary() -> str:
    """Get headcount, average salary in INR, and total salary per department."""
    rows = _query_readonly(
        "SELECT department, COUNT(*) AS employee_count, ROUND(AVG(salary_inr), 0) AS avg_salary_inr, "
        "SUM(salary_inr) AS total_salary_inr FROM employees GROUP BY department ORDER BY employee_count DESC"
    )
    return json.dumps({"count": len(rows), "records": rows})


@mcp.tool()
def check_inventory(category: str | None = None, low_stock_only: bool = False) -> str:
    """Check product stock levels, prices in INR, and low-stock items."""
    conds, params = [], []
    if category and category.strip():
        conds.append("LOWER(category) = LOWER(?)")
        params.append(category.strip())
    if low_stock_only:
        conds.append("stock_qty <= reorder_level")
    sql = (
        "SELECT product_id, sku, name, category, unit_price_inr, stock_qty, reorder_level, "
        "CASE WHEN stock_qty <= reorder_level THEN 'Low Stock' ELSE 'Healthy' END AS stock_status FROM products"
    )
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    rows = _query_readonly(sql + " ORDER BY stock_qty ASC", tuple(params))
    return json.dumps({"count": len(rows), "records": rows})


@mcp.tool()
def get_sales_records(
    region: str | None = None,
    product_name: str | None = None,
    limit: int = 25,
) -> str:
    """Retrieve sales transactions joined with product and sales representative details."""
    conds, params = [], []
    if region and region.strip():
        conds.append("LOWER(s.region) = LOWER(?)")
        params.append(region.strip())
    if product_name and product_name.strip():
        conds.append("LOWER(p.name) LIKE LOWER(?)")
        params.append(f"%{product_name.strip()}%")
    sql = (
        "SELECT s.sale_id, s.sale_date, p.name AS product_name, p.category, "
        "e.full_name AS sales_rep, s.region, s.quantity, s.total_amount_inr "
        "FROM sales s JOIN products p ON s.product_id = p.product_id JOIN employees e ON s.emp_id = e.emp_id"
    )
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    params.append(max(1, min(int(limit), 100)))
    rows = _query_readonly(sql + " ORDER BY s.sale_date DESC LIMIT ?", tuple(params))
    return json.dumps({
        "count": len(rows),
        "total_revenue_inr": sum(r["total_amount_inr"] for r in rows),
        "records": rows,
    })


@mcp.tool()
def run_readonly_sql(query: str) -> str:
    """Execute a single validated SELECT query against the SQLite database."""
    rows = _query_readonly(query)
    return json.dumps({"count": len(rows), "records": rows})


if __name__ == "__main__":
    mcp.run(transport="stdio")