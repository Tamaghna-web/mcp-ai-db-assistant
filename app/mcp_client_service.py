import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from mcp_server.db_server import (
    check_inventory,
    get_department_summary,
    get_employees,
    get_sales_records,
    run_readonly_sql,
)

TOOL_REGISTRY: dict[str, Any] = {
    "get_employees": get_employees,
    "get_department_summary": get_department_summary,
    "check_inventory": check_inventory,
    "get_sales_records": get_sales_records,
    "run_readonly_sql": run_readonly_sql,
}

SYSTEM_INSTRUCTION = (
    "You are a helpful AI database assistant connected to a SQLite company database via MCP tools. "
    "Always call the appropriate tool(s) to fetch live data before answering questions about employees, "
    "departments, inventory, or sales. Never guess or fabricate database rows, numbers, or totals. "
    "All currency values are in Indian Rupees (INR / ₹). Give a clear, concise explanation of the findings, "
    "and state that write operations are disabled in read-only mode."
)


@dataclass
class AssistantResult:
    explanation: str
    records: list[dict[str, Any]] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)
    error: str | None = None


def _unwrap_exception(exc: BaseException) -> str:
    if isinstance(exc, BaseExceptionGroup):
        return " | ".join(_unwrap_exception(sub) for sub in exc.exceptions)
    return f"{type(exc).__name__}: {exc}"


def _is_transient_overload(exc: BaseException) -> bool:
    msg = _unwrap_exception(exc).lower()
    return "503" in msg or "unavailable" in msg or "429" in msg or "resource_exhausted" in msg


def _extract_records(raw_text: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(raw_text)
        if isinstance(data, dict) and isinstance(data.get("records"), list):
            return [r for r in data["records"] if isinstance(r, dict)]
    except json.JSONDecodeError:
        pass
    return []


def _execute_registered_tool(fn_name: str, fn_args: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    tool_fn = TOOL_REGISTRY.get(fn_name)
    if tool_fn is None:
        return json.dumps({"error": f"Unknown tool: {fn_name}"}), []
    raw_output = tool_fn(**fn_args)
    payload = raw_output if isinstance(raw_output, str) else json.dumps(raw_output)
    return payload, _extract_records(payload)


def _generate_with_retry_and_fallback(
    client: genai.Client,
    primary_model: str,
    contents: list[types.Content],
    cfg: types.GenerateContentConfig,
) -> Any:
    models_to_try = [primary_model]
    if "gemini-2.5-pro" not in models_to_try:
        models_to_try.append("gemini-2.5-pro")

    last_exc: BaseException | None = None
    for model_id in models_to_try:
        for attempt in range(3):
            try:
                return client.models.generate_content(model=model_id, contents=contents, config=cfg)
            except BaseException as exc:
                last_exc = exc
                if _is_transient_overload(exc) and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
    assert last_exc is not None
    raise last_exc


def ask_database_assistant(
    user_question: str,
    chat_history: list[dict[str, str]] | None = None,
    model_name: str | None = None,
) -> AssistantResult:
    q = (user_question or "").strip()
    if not q:
        return AssistantResult("", error="Please enter a non-empty question.")
    if len(q) > 1000:
        return AssistantResult("", error="Question is too long (maximum 1,000 characters).")

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key or api_key == "your_google_gemini_api_key_here":
        return AssistantResult("", error="GEMINI_API_KEY is missing or still set to the placeholder in .env.")

    model = model_name or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    records: list[dict[str, Any]] = []
    tools_used: list[str] = []

    try:
        client = genai.Client(api_key=api_key)

        contents: list[types.Content] = []
        for m in (chat_history or [])[-8:]:
            text = (m.get("content") or "").strip()
            if text:
                role = "user" if m.get("role") == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=q)]))

        cfg = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=list(TOOL_REGISTRY.values()),
            temperature=0.1,
        )

        for _ in range(6):
            resp = _generate_with_retry_and_fallback(client, model, contents, cfg)
            content = resp.candidates[0].content if resp.candidates else None
            if not content or not content.parts:
                break

            contents.append(content)
            calls = [p.function_call for p in content.parts if getattr(p, "function_call", None)]
            if not calls:
                return AssistantResult(
                    explanation=(resp.text or "").strip() or "Query completed.",
                    records=records,
                    tools_used=tools_used,
                )

            resp_parts: list[types.Part] = []
            for fc in calls:
                fn_name = fc.name
                fn_args = dict(fc.args) if fc.args else {}
                tools_used.append(fn_name)
                try:
                    payload, extracted = _execute_registered_tool(fn_name, fn_args)
                    records.extend(extracted)
                except Exception as tool_exc:
                    payload = json.dumps({"error": f"{type(tool_exc).__name__}: {tool_exc}"})

                resp_parts.append(
                    types.Part.from_function_response(
                        name=fn_name,
                        response={"result": payload},
                    )
                )

            contents.append(types.Content(role="user", parts=resp_parts))

        return AssistantResult("Reached tool-calling step limit.", records, tools_used)

    except BaseException as exc:
        return AssistantResult("", records, tools_used, error=f"Assistant error: {_unwrap_exception(exc)}")