"""FastAPI microservice: SQL Assistant.

Endpoint:
    POST /analyze  {"question": "What was the total revenue?"}
    POST /analyze  {"query": "SELECT ..."}

Behavior:
    - Inspects the SQLite schema first.
    - Enforces read-only SELECT (never writes).
    - Returns a structured summary: schema, executed query, columns, rows.

The public demo maps a bounded set of business questions to SQL. It also
accepts validated SELECT queries from the skill and returns structured results.
The database connection is read-only.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .database import get_connection
from .executor import get_schema, run_query

app = FastAPI(
    title="Fasten_Your_Seat_Belts SQL Assistant",
    version="0.1.0",
    description="Read-only business analytics over Kaggle Online Retail transactions.",
)

# Write-command markers: ask the service to reject anything that looks like a
# data-modification or DDL statement in the natural-language path.
_WRITE_MARKERS = ("DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE")
_WRITE_PHRASES = (
    "drop table",
    "delete from",
    "insert into",
    "update ",
    "alter table",
    "create table",
)

# This bounded intent map supports the public demo without a generated-SQL model.
_INTENT_QUERIES = {
    "top products": """
        SELECT description, SUM(quantity) AS units_sold,
               ROUND(SUM(quantity * unit_price), 2) AS revenue_gbp
        FROM transactions
        WHERE invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0
        GROUP BY stock_code, description
        ORDER BY units_sold DESC
        LIMIT 10
    """,
    "revenue by country": """
        SELECT country, ROUND(SUM(quantity * unit_price), 2) AS revenue_gbp
        FROM transactions
        WHERE invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0
        GROUP BY country
        ORDER BY revenue_gbp DESC
        LIMIT 10
    """,
    "monthly revenue": """
        SELECT strftime('%Y-%m', invoice_date) AS month,
               ROUND(SUM(quantity * unit_price), 2) AS revenue_gbp
        FROM transactions
        WHERE invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0
        GROUP BY month
        ORDER BY month
    """,
    "total revenue": """
        SELECT ROUND(SUM(quantity * unit_price), 2) AS revenue_gbp,
               COUNT(DISTINCT invoice_no) AS invoice_count
        FROM transactions
        WHERE invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0
    """,
}

# Match more specific questions before generic sales/revenue questions.
_KEY_PHRASES = {
    "top products": [
        "top product",
        "top selling",
        "top-selling",
        "best selling",
        "best-selling",
        "most popular",
    ],
    "revenue by country": ["by country", "by countries", "country", "countries"],
    "monthly revenue": ["monthly", "by month", "month", "trend", "over time"],
    "total revenue": ["total revenue", "total sales", "revenue", "sales", "turnover"],
}


def _match_intent(question: str) -> str | None:
    q = question.lower()
    for intent, phrases in _KEY_PHRASES.items():
        if any(ph in q for ph in phrases):
            return intent
    return None


class AnalyzeRequest(BaseModel):
    question: str | None = None
    """Supported retail analytics question."""
    query: str | None = None
    """Pre-built read-only SELECT query."""


class AnalyzeResponse(BaseModel):
    tables: dict
    query: str
    columns: list
    rows: list
    message: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "Fasten_Your_Seat_Belts SQL Assistant"}


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    conn = get_connection()
    try:
        # --- Skill-driven path: the agent hands us a pre-built SELECT. -----
        if req.query is not None:
            query = req.query.strip()
            cols, rows = run_query(conn, query)
            return AnalyzeResponse(
                tables=get_schema(conn),
                query=query,
                columns=cols,
                rows=rows,
                message="Read-only query executed successfully.",
            )
        # --- Natural-language path (service-side fallback mapping). --------
        if req.question is None:
            raise HTTPException(status_code=400, detail="Provide 'question' or 'query'.")
        if any(marker in req.question.upper() for marker in _WRITE_MARKERS) or any(
            ph in req.question.upper() for ph in _WRITE_PHRASES
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Write commands and data modifications are not allowed. "
                    "Only read-only SELECT queries can be executed."
                ),
            )
        schema = get_schema(conn)
        intent = _match_intent(req.question)
        if intent is None:
            raise HTTPException(
                status_code=400,
                detail=(
                    "I can only answer read-only analytical questions. "
                    "Ask about total revenue, revenue by country, top products, "
                    "or monthly revenue."
                ),
            )
        query = _INTENT_QUERIES[intent]
        cols, rows = run_query(conn, query)
        return AnalyzeResponse(
            tables=schema,
            query=query,
            columns=cols,
            rows=rows,
            message="Read-only query executed successfully.",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        conn.close()
