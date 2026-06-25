"""Financial AI agent powered by Claude with tool use."""

import json
from datetime import date, timedelta
from decimal import Decimal

import anthropic
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services import reporting_service, tax_service, bookkeeping_service
from app.models.accounting import Transaction, Account, Category, TransactionType
from app.models.invoice import Invoice, InvoiceStatus


_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


FINANCIAL_TOOLS = [
    {
        "name": "get_profit_loss",
        "description": "Get profit and loss report for a date range. Shows total revenue, expenses, net income, and breakdown by category.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date in YYYY-MM-DD format"},
                "end_date": {"type": "string", "description": "End date in YYYY-MM-DD format"},
            },
            "required": ["start_date", "end_date"],
        },
    },
    {
        "name": "get_cash_flow",
        "description": "Get cash flow statement for a date range with monthly breakdown.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date in YYYY-MM-DD format"},
                "end_date": {"type": "string", "description": "End date in YYYY-MM-DD format"},
            },
            "required": ["start_date", "end_date"],
        },
    },
    {
        "name": "get_tax_summary",
        "description": "Get tax summary including estimated taxes owed, deductions, and quarterly estimates.",
        "input_schema": {
            "type": "object",
            "properties": {
                "year": {"type": "integer", "description": "Tax year (e.g. 2024)"},
                "country": {"type": "string", "description": "Country code (US, UK, CA, AU)", "default": "US"},
            },
            "required": ["year"],
        },
    },
    {
        "name": "get_top_expenses",
        "description": "Get top expense categories for a date range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date in YYYY-MM-DD format"},
                "end_date": {"type": "string", "description": "End date in YYYY-MM-DD format"},
                "limit": {"type": "integer", "description": "Number of top categories to return", "default": 10},
            },
            "required": ["start_date", "end_date"],
        },
    },
    {
        "name": "get_revenue_trend",
        "description": "Get monthly revenue trend for a date range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date in YYYY-MM-DD format"},
                "end_date": {"type": "string", "description": "End date in YYYY-MM-DD format"},
            },
            "required": ["start_date", "end_date"],
        },
    },
    {
        "name": "get_outstanding_invoices",
        "description": "Get list of unpaid/overdue invoices.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_tax_deadlines",
        "description": "Get upcoming tax deadlines within the next 90 days.",
        "input_schema": {
            "type": "object",
            "properties": {
                "days_ahead": {"type": "integer", "description": "Number of days to look ahead", "default": 90},
            },
            "required": [],
        },
    },
    {
        "name": "get_account_balances",
        "description": "Get current balances for all accounts.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]


def _execute_tool(tool_name: str, tool_input: dict, db: Session, org_id: str) -> str:
    try:
        if tool_name == "get_profit_loss":
            start = date.fromisoformat(tool_input["start_date"])
            end = date.fromisoformat(tool_input["end_date"])
            result = reporting_service.profit_and_loss(db, org_id, start, end)
            return json.dumps(result)

        elif tool_name == "get_cash_flow":
            start = date.fromisoformat(tool_input["start_date"])
            end = date.fromisoformat(tool_input["end_date"])
            result = reporting_service.cash_flow_statement(db, org_id, start, end)
            return json.dumps(result)

        elif tool_name == "get_tax_summary":
            year = tool_input["year"]
            country = tool_input.get("country", "US")
            result = tax_service.generate_tax_summary(db, org_id, year, country)
            return json.dumps(result)

        elif tool_name == "get_top_expenses":
            start = date.fromisoformat(tool_input["start_date"])
            end = date.fromisoformat(tool_input["end_date"])
            limit = tool_input.get("limit", 10)
            report = reporting_service.expense_report(db, org_id, start, end)
            report["by_category"] = report["by_category"][:limit]
            return json.dumps(report)

        elif tool_name == "get_revenue_trend":
            start = date.fromisoformat(tool_input["start_date"])
            end = date.fromisoformat(tool_input["end_date"])
            result = reporting_service.revenue_report(db, org_id, start, end)
            return json.dumps(result)

        elif tool_name == "get_outstanding_invoices":
            invoices = db.query(Invoice).filter(
                Invoice.org_id == org_id,
                Invoice.status.in_([InvoiceStatus.sent, InvoiceStatus.overdue, InvoiceStatus.partial]),
            ).all()
            data = [
                {
                    "id": inv.id,
                    "invoice_number": inv.invoice_number,
                    "status": inv.status.value,
                    "total": float(inv.total),
                    "amount_paid": float(inv.amount_paid),
                    "due_date": str(inv.due_date),
                    "days_overdue": max(0, (date.today() - inv.due_date).days),
                }
                for inv in invoices
            ]
            return json.dumps({"outstanding_invoices": data, "count": len(data), "total_outstanding": sum(d["total"] - d["amount_paid"] for d in data)})

        elif tool_name == "get_tax_deadlines":
            days_ahead = tool_input.get("days_ahead", 90)
            result = tax_service.get_upcoming_deadlines(db, org_id, days_ahead)
            return json.dumps({"deadlines": result})

        elif tool_name == "get_account_balances":
            accounts = db.query(Account).filter(Account.org_id == org_id, Account.is_active == True).all()  # noqa: E712
            data = [{"name": a.name, "type": a.account_type.value, "balance": float(a.balance), "currency": a.currency} for a in accounts]
            return json.dumps({"accounts": data})

        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

    except Exception as e:
        return json.dumps({"error": str(e)})


def chat(
    db: Session,
    org_id: str,
    user_message: str,
    conversation_history: list[dict] | None = None,
) -> dict:
    """Process a financial question and return AI response with tool use."""
    client = _get_client()
    today = date.today()
    current_year = today.year

    system_prompt = f"""You are an expert AI financial advisor and accountant for a small business.
You have access to the business's real financial data through tools.
Today's date is {today}. Current tax year: {current_year}.

Your role:
- Answer questions about the business's finances accurately using the available tools
- Provide actionable insights and recommendations
- Explain financial concepts in plain language
- Flag potential issues (high expenses, overdue invoices, upcoming tax deadlines)
- Be concise but thorough

When analyzing data:
- Always compare to relevant benchmarks or prior periods when possible
- Highlight trends and anomalies
- Provide specific, actionable recommendations
- Format numbers as currency when appropriate"""

    messages = list(conversation_history or [])
    messages.append({"role": "user", "content": user_message})

    response = client.messages.create(
        model=settings.ai_model,
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=system_prompt,
        tools=FINANCIAL_TOOLS,
        messages=messages,
    )

    tool_calls_made = []
    while response.stop_reason == "tool_use":
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                tool_result = _execute_tool(block.name, block.input, db, org_id)
                tool_calls_made.append({"tool": block.name, "input": block.input})
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": tool_result,
                })

        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})

        response = client.messages.create(
            model=settings.ai_model,
            max_tokens=4096,
            thinking={"type": "adaptive"},
            system=system_prompt,
            tools=FINANCIAL_TOOLS,
            messages=messages,
        )

    final_text = ""
    for block in response.content:
        if hasattr(block, "text"):
            final_text += block.text

    messages.append({"role": "assistant", "content": response.content})

    return {
        "response": final_text,
        "tool_calls": tool_calls_made,
        "conversation_history": messages,
    }


def generate_insights(db: Session, org_id: str) -> dict:
    """Generate proactive financial insights for the dashboard."""
    client = _get_client()
    today = date.today()
    start_of_month = today.replace(day=1)
    start_of_year = today.replace(month=1, day=1)

    pl_month = reporting_service.profit_and_loss(db, org_id, start_of_month, today)
    pl_ytd = reporting_service.profit_and_loss(db, org_id, start_of_year, today)
    tax_summary = tax_service.generate_tax_summary(db, org_id, today.year)
    deadlines = tax_service.get_upcoming_deadlines(db, org_id, 60)

    overdue_invoices = db.query(Invoice).filter(
        Invoice.org_id == org_id,
        Invoice.status == InvoiceStatus.overdue,
    ).count()

    context = json.dumps({
        "current_month_pl": pl_month,
        "year_to_date_pl": pl_ytd,
        "tax_summary": tax_summary,
        "upcoming_deadlines": deadlines,
        "overdue_invoice_count": overdue_invoices,
        "today": str(today),
    })

    response = client.messages.create(
        model=settings.ai_model,
        max_tokens=2048,
        thinking={"type": "adaptive"},
        messages=[
            {
                "role": "user",
                "content": f"""Analyze this financial data and provide 3-5 concise, actionable insights for a small business owner.
Focus on: cash flow health, tax planning, collection issues, spending trends.
Format as a JSON array of insights with fields: title, description, severity (info/warning/critical), action.

Financial data:
{context}""",
            }
        ],
    )

    text = ""
    for block in response.content:
        if hasattr(block, "text"):
            text += block.text

    try:
        start = text.find("[")
        end = text.rfind("]") + 1
        insights = json.loads(text[start:end])
    except Exception:
        insights = [{"title": "Financial Summary", "description": text, "severity": "info", "action": None}]

    return {"insights": insights, "generated_at": str(today)}
