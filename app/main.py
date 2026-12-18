import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import Body, Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from app.auth import ROLES, issue_token, user_from_token
from app.db import (
    assign_ticket,
    backfill_missing_due_dates,
    close_ticket,
    count_closed_breaches,
    count_open_by_level,
    get_ticket,
    set_ticket_level,
    init_db,
    insert_response,
    insert_ticket,
    list_responses,
    list_tickets,
    review_sla,
)

PRIORITIES = frozenset({"Alta", "Baja", "Media", "Crítica"})
# Horas corridas desde la creación: (primera respuesta, resolución).
SLA_HOURS = {
    "Crítica": (1, 4),
    "Alta": (4, 8),
    "Media": (8, 24),
    "Baja": (24, 72),
}
CATEGORIES = frozenset({"Abierto", "Cerrado", "En proceso"})
REQUIRED_FIELDS = ("category", "priority", "description")
STATUS_OPEN = "abierto"
STATUS_IN_PROGRESS = "en proceso"
STATUS_CLOSED = "cerrado"
INITIAL_LEVEL = 1
MAX_LEVEL = 3
MAX_DESCRIPTION_LENGTH = 100
MAX_RESPONSE_LENGTH = 100


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    backfill_missing_due_dates(SLA_HOURS)
    yield


app = FastAPI(lifespan=lifespan)


def to_iso8601(moment: datetime) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc).replace(microsecond=0)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def response_json(row) -> dict:
    return {
        "id": str(row["id"]),
        "ticket_id": str(row["ticket_id"]),
        "author": row["author"],
        "text": row["text"],
        "created_at": to_iso8601(row["created_at"]),
    }


def ticket_json(row, responses=None) -> dict:
    payload = {
        "id": str(row["id"]),
        "client": row["client"],
        "category": row["category"],
        "priority": row["priority"],
        "description": row["description"],
        "status": row["status"],
        "level": row["level"],
        "created_at": to_iso8601(row["created_at"]),
        "assignee": row["assignee"],
        "first_response_due_at": to_iso8601(row["first_response_due_at"]),
        "resolution_due_at": to_iso8601(row["resolution_due_at"]),
        "first_response_breached": row["first_response_breached"],
        "resolution_breached": row["resolution_breached"],
    }
    if responses is not None:
        payload["responses"] = [response_json(item) for item in responses]
    return payload


def missing_fields(body: dict, fields: tuple[str, ...]) -> list[str]:
    missing = []
    for field in fields:
        value = body.get(field)
        if not isinstance(value, str) or value == "":
            missing.append(field)
    return missing


def current_user(authorization: str | None = Header(default=None)) -> dict:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="login requerido")
    user = user_from_token(authorization.removeprefix("Bearer ").strip())
    if user is None:
        raise HTTPException(status_code=401, detail="login requerido")
    return user


def reject(status_code: int, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detail})


def parse_ticket_id(ticket_id: str):
    try:
        return uuid.UUID(ticket_id)
    except ValueError:
        return None


@app.post("/login")
def login(body: dict = Body(default=None)):
    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"missing": ["client"]})
    name = body.get("client")
    if not isinstance(name, str) or name == "":
        return JSONResponse(status_code=400, content={"missing": ["client"]})
    role = body.get("role", "client")
    if role not in ROLES:
        return reject(400, "rol inválido")
    return {"token": issue_token(name, role), "client": name, "role": role}


@app.post("/tickets")
def create_ticket(body: dict = Body(...), user: dict = Depends(current_user)):
    if user["role"] != "client":
        return reject(400, "solo un cliente puede crear tickets")
    missing = missing_fields(body, REQUIRED_FIELDS)
    if missing:
        return JSONResponse(status_code=400, content={"missing": missing})
    if body["category"] not in CATEGORIES:
        return reject(400, "categoría inválida")
    if body["priority"] not in PRIORITIES:
        return reject(400, "prioridad inválida")
    if len(body["description"]) > MAX_DESCRIPTION_LENGTH:
        return reject(400, "la descripción supera los 100 caracteres")
    created_at = datetime.now(timezone.utc)
    first_hours, resolution_hours = SLA_HOURS[body["priority"]]
    row = insert_ticket(
        uuid.uuid4(),
        user["name"],
        body["category"],
        body["priority"],
        body["description"],
        STATUS_OPEN,
        INITIAL_LEVEL,
        created_at,
        created_at + timedelta(hours=first_hours),
        created_at + timedelta(hours=resolution_hours),
    )
    return JSONResponse(status_code=201, content=ticket_json(row))


@app.get("/tickets/{ticket_id}")
def read_ticket(ticket_id: str, user: dict = Depends(current_user)):
    parsed = parse_ticket_id(ticket_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    row = get_ticket(parsed)
    if row is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    if user["role"] == "client" and row["client"] != user["name"]:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    if user["role"] not in ROLES:
        raise HTTPException(status_code=401, detail="login requerido")
    responses = list_responses(parsed)
    return ticket_json(row, responses=responses)


@app.get("/tickets")
def read_tickets(user: dict = Depends(current_user)):
    if user["role"] != "client":
        return reject(400, "solo un cliente puede listar sus tickets")
    return [ticket_json(row) for row in list_tickets(user["name"])]


@app.post("/tickets/{ticket_id}/assign")
def assign(ticket_id: str, body: dict = Body(...), user: dict = Depends(current_user)):
    if user["role"] != "agent":
        return reject(400, "solo un agente puede asignar")
    parsed = parse_ticket_id(ticket_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    current = get_ticket(parsed)
    if current is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    if current["status"] == STATUS_CLOSED:
        return reject(400, "el ticket está cerrado")
    if current["assignee"] is not None:
        return reject(400, "el ticket ya está asignado")
    missing = missing_fields(body, ("assignee",))
    if missing:
        return JSONResponse(status_code=400, content={"missing": missing})
    row = assign_ticket(parsed, body["assignee"], STATUS_IN_PROGRESS)
    return ticket_json(row)


@app.post("/tickets/{ticket_id}/responses")
def create_response(ticket_id: str, body: dict = Body(...), user: dict = Depends(current_user)):
    if user["role"] != "agent":
        return reject(400, "solo un agente puede responder")
    parsed = parse_ticket_id(ticket_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    row = get_ticket(parsed)
    if row is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    if row["status"] == STATUS_CLOSED:
        return reject(400, "el ticket está cerrado")
    if row["assignee"] is None:
        return reject(400, "el ticket no tiene asignado")
    if row["assignee"] != user["name"]:
        return reject(400, "solo el agente asignado puede responder")
    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"missing": ["text"]})
    text = body.get("text")
    if not isinstance(text, str) or text == "":
        return JSONResponse(status_code=400, content={"missing": ["text"]})
    if len(text) > MAX_RESPONSE_LENGTH:
        return reject(400, "la respuesta supera los 100 caracteres")
    created = insert_response(
        uuid.uuid4(),
        parsed,
        user["name"],
        text,
        datetime.now(timezone.utc),
    )
    return JSONResponse(status_code=201, content=response_json(created))


@app.post("/tickets/{ticket_id}/close")
def close(ticket_id: str, user: dict = Depends(current_user)):
    parsed = parse_ticket_id(ticket_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    current = get_ticket(parsed)
    if current is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    if current["status"] == STATUS_CLOSED:
        return reject(400, "el ticket ya está cerrado")
    if current["status"] == STATUS_OPEN or current["assignee"] is None:
        return reject(400, "el ticket no está asignado")
    is_owner = user["role"] == "client" and current["client"] == user["name"]
    is_assignee = user["role"] == "agent" and current["assignee"] == user["name"]
    if not is_owner and not is_assignee:
        return reject(400, "solo el cliente dueño o el agente asignado puede cerrar")
    row = close_ticket(parsed, STATUS_CLOSED)
    return ticket_json(row)


@app.post("/tickets/{ticket_id}/escalate")
def escalate(ticket_id: str, user: dict = Depends(current_user)):
    parsed = parse_ticket_id(ticket_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    current = get_ticket(parsed)
    if current is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    if user["role"] != "agent" or current["assignee"] != user["name"]:
        return reject(400, "solo el agente asignado puede escalar")
    if current["status"] == STATUS_CLOSED:
        return reject(400, "el ticket está cerrado")
    if current["level"] >= MAX_LEVEL:
        return reject(400, "el ticket ya está en el nivel máximo")
    row = set_ticket_level(parsed, current["level"] + 1)
    return ticket_json(row)


@app.post("/sla/review")
def sla_review(user: dict = Depends(current_user)):
    if user["role"] != "agent":
        return reject(400, "solo un agente puede revisar vencimientos")
    marked = review_sla(datetime.now(timezone.utc), STATUS_CLOSED, MAX_LEVEL)
    return {"marked": [str(ticket_id) for ticket_id in marked]}


LEVELS = tuple(range(INITIAL_LEVEL, MAX_LEVEL + 1))
PRIORITY_ORDER = ("Crítica", "Alta", "Media", "Baja")
DEADLINES = ("first_response", "resolution")


def require_operations(user: dict) -> JSONResponse | None:
    if user["role"] != "operations":
        return reject(400, "solo operaciones puede ver los reportes")
    return None


def compliance(closed: int, breached: int) -> dict:
    met = closed - breached
    pct = None
    if closed:
        exact = Decimal(met * 100) / Decimal(closed)
        pct = float(exact.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    return {"closed": closed, "breached": breached, "met": met, "compliance_pct": pct}


def compliance_group(closed: int, breaches: dict) -> dict:
    return {deadline: compliance(closed, breaches[deadline]) for deadline in DEADLINES}


@app.get("/reports/open-by-level")
def report_open_by_level(user: dict = Depends(current_user)):
    rejected = require_operations(user)
    if rejected is not None:
        return rejected
    counts = count_open_by_level(STATUS_CLOSED)
    return {"levels": [{"level": level, "open": counts.get(level, 0)} for level in LEVELS]}


@app.get("/reports/sla-compliance")
def report_sla_compliance(user: dict = Depends(current_user)):
    rejected = require_operations(user)
    if rejected is not None:
        return rejected
    rows = {row["priority"]: row for row in count_closed_breaches(STATUS_CLOSED)}
    by_priority = {}
    total_closed = 0
    total_breaches = dict.fromkeys(DEADLINES, 0)
    for priority in PRIORITY_ORDER:
        row = rows.get(priority)
        closed = row["closed"] if row else 0
        breaches = {deadline: row[f"{deadline}_breached"] if row else 0 for deadline in DEADLINES}
        by_priority[priority] = compliance_group(closed, breaches)
        total_closed += closed
        for deadline in DEADLINES:
            total_breaches[deadline] += breaches[deadline]
    return {"total": compliance_group(total_closed, total_breaches), "by_priority": by_priority}
