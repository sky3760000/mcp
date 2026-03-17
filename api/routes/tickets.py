from fastapi import APIRouter, HTTPException
import database.tickets as db_tickets
import database.patterns as db_patterns
import rag.patterns_collection as rag_patterns
from api.schemas import TicketResolve

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("/")
def list_tickets(status: str = "all", limit: int = 100, offset: int = 0):
    if status == "pending":
        return db_tickets.get_pending_tickets(limit)
    return db_tickets.get_all_tickets(limit, offset)


@router.get("/stats")
def ticket_stats():
    return {"pending": db_tickets.pending_count()}


@router.get("/{ticket_id}")
def get_ticket(ticket_id: str):
    t = db_tickets.get_ticket(ticket_id)
    if not t:
        raise HTTPException(404, "Ticket not found")
    return t


@router.post("/{ticket_id}/resolve")
def resolve_ticket(ticket_id: str, body: TicketResolve):
    ticket = db_tickets.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    if ticket["status"] != "pending":
        raise HTTPException(400, "Ticket already resolved")

    db_tickets.resolve_ticket(ticket_id, body.status, body.comment or None)

    if body.status == "approved":
        import re as _re
        raw = ticket["raw_value"]
        suggested = ticket["suggested_value"]
        transform_expr = f"'{suggested}'"
        pid = db_patterns.add_pattern(
            pattern_regex=_re.escape(raw),
            transformation=ticket.get("pattern_description", ""),
            transform_expr=transform_expr,
        )
        rag_patterns.add_pattern(
            pattern_id=pid,
            pattern_regex=_re.escape(raw),
            transformation=ticket.get("pattern_description", ""),
            transform_expr=transform_expr,
            confidence_threshold=0.85,
        )
        return {"success": True, "action": "approved", "pattern_id": pid}

    return {"success": True, "action": "rejected"}
