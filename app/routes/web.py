from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Complaint, MenuItem
from app.services.classifier import ComplaintClassifier


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
classifier = ComplaintClassifier()


@router.get("/", response_class=HTMLResponse)
def root(request: Request):
    return templates.TemplateResponse(request, "index.html", {"page_title": "Hybrid RAG Cafe Complaints"})


@router.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request):
    return templates.TemplateResponse(
        request,
        "chatbot.html",
        {"page_title": "Chai House Complaint Assistant", "conversation": [], "ticket": None},
    )


@router.post("/chat", response_class=HTMLResponse)
def submit_chat(
    request: Request,
    complaint_text: str = Form(...),
    customer_name: str | None = Form(None),
    customer_contact: str | None = Form(None),
    db: Session = Depends(get_db),
):
    menu_items = list(
        db.scalars(select(MenuItem).where(MenuItem.is_available.is_(True)).order_by(MenuItem.display_order))
    )
    classification = classifier.classify(complaint_text, menu_items)
    result = classification["result"]
    complaint = Complaint(
        customer_name=(customer_name or "").strip() or None,
        customer_contact=(customer_contact or "").strip() or None,
        complaint_text=complaint_text.strip(),
        menu_groups=json.dumps(result["menu_group"]),
        item_names=json.dumps(result["item_names"]),
        complaint_types=json.dumps(result["complaint_type"]),
        priority=result["priority"],
        sentiment=result["sentiment"],
        summary=result["summary"],
        recommended_action=result["recommended_action"],
        assigned_team=json.dumps(result["assigned_team"]),
        retrieval_context_json=json.dumps(classification["retrieved_context"]),
        result_json=json.dumps(result),
        status="open",
        source="web_chat",
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return templates.TemplateResponse(
        request,
        "chatbot.html",
        {
            "page_title": "Chai House Complaint Assistant",
            "ticket": complaint,
            "conversation": [
                {"role": "user", "text": complaint_text},
                {"role": "assistant", "text": classification["customer_response"]},
            ],
            "result": result,
        },
    )


@router.get("/dashboard/complaints", response_class=HTMLResponse)
def complaints_dashboard(request: Request, db: Session = Depends(get_db)):
    complaints = list(db.scalars(select(Complaint).order_by(desc(Complaint.created_at))))
    rows = [
        {
            "id": complaint.id,
            "customer_name": complaint.customer_name or "Walk-in / Unknown",
            "priority": complaint.priority,
            "status": complaint.status,
            "summary": complaint.summary,
            "complaint_types": json.loads(complaint.complaint_types or "[]"),
            "menu_groups": json.loads(complaint.menu_groups or "[]"),
            "created_at": complaint.created_at,
        }
        for complaint in complaints
    ]
    return templates.TemplateResponse(
        request,
        "complaints_dashboard.html",
        {"page_title": "Owner Complaint Dashboard", "complaints": rows},
    )


@router.get("/dashboard/complaints/{complaint_id}", response_class=HTMLResponse)
def complaint_detail(complaint_id: int, request: Request, db: Session = Depends(get_db)):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    complaint_view = {
        "id": complaint.id,
        "customer_name": complaint.customer_name or "Walk-in / Unknown",
        "customer_contact": complaint.customer_contact or "-",
        "complaint_text": complaint.complaint_text,
        "priority": complaint.priority,
        "sentiment": complaint.sentiment,
        "summary": complaint.summary,
        "recommended_action": complaint.recommended_action,
        "status": complaint.status,
        "source": complaint.source,
        "menu_groups": json.loads(complaint.menu_groups or "[]"),
        "item_names": json.loads(complaint.item_names or "[]"),
        "complaint_types": json.loads(complaint.complaint_types or "[]"),
        "assigned_team": json.loads(complaint.assigned_team or "[]"),
        "retrieval_context": json.loads(complaint.retrieval_context_json or "[]"),
        "result_json": json.dumps(json.loads(complaint.result_json or "{}"), indent=2),
        "created_at": complaint.created_at,
    }
    return templates.TemplateResponse(
        request,
        "complaint_detail.html",
        {"page_title": "Complaint Detail", "complaint": complaint_view},
    )


@router.get("/health")
def health():
    return {"status": "ok", "app": "hybrid-rag-cafe-complaints"}
