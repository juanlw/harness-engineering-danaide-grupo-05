import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Body, Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from app.auth import client_from_token, issue_token
from app.db import get_ticket, init_db, insert_ticket, list_tickets

PRIORITIES = frozenset({"Alta", "Baja", "Media", "Crítica"})
CATEGORIES = frozenset({"Abierto", "Cerrado", "En proceso"})
REQUIRED_FIELDS = ("client", "category", "priority", "description")
STATUS_OPEN = "abierto"
INITIAL_LEVEL = 1
MAX_DESCRIPTION_LENGTH = 100


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


def to_iso8601(moment: datetime) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc).replace(microsecond=0)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def ticket_json(row) -> dict:
    return {
        "id": str(row["id"]),
        "client": row["client"],
        "category": row["category"],
        "priority": row["priority"],
        "description": row["description"],
        "status": row["status"],
        "level": row["level"],
        "created_at": to_iso8601(row["created_at"]),
    }


def missing_fields(body: dict) -> list[str]:
    missing = []
    for field in REQUIRED_FIELDS:
        value = body.get(field)
        if not isinstance(value, str) or value == "":
            missing.append(field)
    return missing


def current_client(authorization: str | None = Header(default=None)) -> str:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="login requerido")
    name = client_from_token(authorization.removeprefix("Bearer ").strip())
    if name is None:
        raise HTTPException(status_code=401, detail="login requerido")
    return name


def reject(status_code: int, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detail})


@app.post("/login")
def login(body: dict = Body(default=None)):
    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"missing": ["client"]})
    name = body.get("client")
    if not isinstance(name, str) or name == "":
        return JSONResponse(status_code=400, content={"missing": ["client"]})
    return {"token": issue_token(name), "client": name}


@app.post("/tickets")
def create_ticket(body: dict = Body(...), session_client: str = Depends(current_client)):
    missing = missing_fields(body)
    if missing:
        return JSONResponse(status_code=400, content={"missing": missing})
    if body["client"] != session_client:
        return reject(400, "el cliente no coincide con la sesión")
    if body["category"] not in CATEGORIES:
        return reject(400, "categoría inválida")
    if body["priority"] not in PRIORITIES:
        return reject(400, "prioridad inválida")
    if len(body["description"]) > MAX_DESCRIPTION_LENGTH:
        return reject(400, "la descripción supera los 100 caracteres")
    row = insert_ticket(
        uuid.uuid4(),
        body["client"],
        body["category"],
        body["priority"],
        body["description"],
        STATUS_OPEN,
        INITIAL_LEVEL,
        datetime.now(timezone.utc),
    )
    return JSONResponse(status_code=201, content=ticket_json(row))


@app.get("/tickets/{ticket_id}")
def read_ticket(ticket_id: str, session_client: str = Depends(current_client)):
    try:
        parsed = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="el ticket no existe") from None
    row = get_ticket(parsed)
    if row is None:
        raise HTTPException(status_code=404, detail="el ticket no existe")
    if row["client"] != session_client:
        raise HTTPException(status_code=403, detail="no autorizado")
    return ticket_json(row)


@app.get("/tickets")
def read_tickets(session_client: str = Depends(current_client)):
    return [ticket_json(row) for row in list_tickets(session_client)]
