"""
Routes for chatbot, messaging, documents sharing, and feedback submissions.
"""
from fastapi import APIRouter, Request, Depends, HTTPException, Form, UploadFile, File
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
import os
import shutil
import uuid

from database import get_db
from models.user import User, UserRole
from models.chat import ChatMessage, Feedback, SharedDocument

router = APIRouter(tags=["chat"])
templates = Jinja2Templates(directory="templates")


# Helper function to check login & roles
def get_current_user(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Non authentifié")
    return user


def require_admin(request: Request):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=302, headers={"Location": "/login"})
    return user


# ── Learner API (Chatbot interactions) ────────────────────────────────

@router.get("/api/chat/history")
async def get_chat_history(request: Request, db: Session = Depends(get_db)):
    """Retrieve chat history for the logged-in learner."""
    user = get_current_user(request)
    messages = db.query(ChatMessage).filter(
        ChatMessage.user_id == user["id"]
    ).order_by(ChatMessage.created_at.asc()).all()

    return [{
        "id": msg.id,
        "sender": msg.sender,
        "message": msg.message,
        "created_at": msg.created_at.isoformat(),
        "is_read": msg.is_read
    } for msg in messages]


@router.post("/api/chat/send")
async def send_message(
    request: Request,
    message: str = Form(...),
    db: Session = Depends(get_db)
):
    """Receive a message from the learner and generate chatbot automated reply if applicable."""
    user = get_current_user(request)
    
    # 1. Save learner message
    learner_msg = ChatMessage(
        user_id=user["id"],
        sender="learner",
        message=message.strip(),
        is_read=False
    )
    db.add(learner_msg)
    db.flush()  # Populate learner_msg.id

    # 2. Analyze message and generate bot reply if relevant
    msg_lower = message.lower()
    bot_reply = None

    if any(kw in msg_lower for kw in ["bonjour", "salut", "hello", "coucou"]):
        bot_reply = (
            "Bonjour ! Je suis votre assistant virtuel. Je peux vous aider à :\n"
            "1. Poser une question à votre formateur.\n"
            "2. Obtenir des documents de formation (tapez 'documents').\n"
            "3. Soumettre une suggestion d'amélioration (tapez 'suggestion')."
        )
    elif any(kw in msg_lower for kw in ["document", "guide", "pdf", "télécharger", "ficher"]):
        docs = db.query(SharedDocument).order_by(SharedDocument.uploaded_at.desc()).all()
        if docs:
            doc_list = "\n".join([f"• [{doc.title}](/learner/document/download/{doc.id}) ({doc.file_size})" for doc in docs])
            bot_reply = f"Voici les documents disponibles en téléchargement :\n\n{doc_list}"
        else:
            bot_reply = "Aucun document n'est disponible en téléchargement pour le moment. Votre formateur en ajoutera bientôt."
    elif any(kw in msg_lower for kw in ["suggestion", "amélioration", "amelioration", "bug", "idee", "idée"]):
        bot_reply = (
            "Pour nous aider à améliorer l'outil, vous pouvez cliquer sur le bouton "
            "**'💡 Proposer une amélioration'** ci-dessus. Votre idée sera enregistrée directement "
            "dans notre tableau de suivi des développements !"
        )
    elif any(kw in msg_lower for kw in ["formation actuelle", "autre formation", "produit vu dans", "autre sujet"]):
        bot_reply = (
            "Entendu ! Veuillez saisir votre question ci-dessous, elle sera transmise à votre formateur."
        )
    elif "question" in msg_lower:
        bot_reply = (
            "<strong>Poser une question</strong>\n"
            "Veuillez choisir une option ci-dessous :"
        )
    elif any(kw in msg_lower for kw in ["formateur", "prof", "aide", "compte", "bloqué"]):
        bot_reply = (
            "Votre demande a bien été enregistrée. J'ai notifié votre formateur, "
            "il reviendra vers vous avec une réponse très bientôt !"
        )
    else:
        # Default fallback
        bot_reply = (
            "J'ai bien reçu votre message et je l'ai transmis au formateur. "
            "Si vous souhaitez consulter les documents partagés, écrivez 'documents'."
        )

    # Save bot message if generated
    bot_msg_data = None
    if bot_reply:
        bot_msg = ChatMessage(
            user_id=user["id"],
            sender="bot",
            message=bot_reply,
            is_read=True
        )
        db.add(bot_msg)
        db.flush()  # Populate bot_msg.id
        bot_msg_data = {
            "id": bot_msg.id,
            "sender": bot_msg.sender,
            "message": bot_msg.message,
            "created_at": bot_msg.created_at.isoformat(),
            "is_read": bot_msg.is_read
        }

    db.commit()

    return JSONResponse({
        "status": "success",
        "learner_message": {
            "id": learner_msg.id,
            "sender": learner_msg.sender,
            "message": learner_msg.message,
            "created_at": learner_msg.created_at.isoformat(),
            "is_read": learner_msg.is_read
        },
        "bot_message": bot_msg_data
    })


@router.post("/api/chat/feedback")
async def submit_feedback(
    request: Request,
    content: str = Form(...),
    db: Session = Depends(get_db)
):
    """Submit tool improvement feedback."""
    user = get_current_user(request)
    
    feedback = Feedback(
        user_id=user["id"],
        content=content.strip(),
        status="En attente"
    )
    db.add(feedback)
    
    # Save a system bot confirmation in the chat
    bot_msg = ChatMessage(
        user_id=user["id"],
        sender="bot",
        message=f"Merci ! Votre suggestion d'amélioration a été transmise au formateur :\n\n_« {content.strip()} »_",
        is_read=True
    )
    db.add(bot_msg)
    db.flush()
    db.commit()

    return JSONResponse({
        "status": "success",
        "bot_message": {
            "id": bot_msg.id,
            "sender": bot_msg.sender,
            "message": bot_msg.message,
            "created_at": bot_msg.created_at.isoformat(),
            "is_read": bot_msg.is_read
        }
    })


@router.post("/api/chat/clear")
async def clear_chat(request: Request, db: Session = Depends(get_db)):
    """Delete all chat messages for the logged-in learner."""
    user = get_current_user(request)
    db.query(ChatMessage).filter(ChatMessage.user_id == user["id"]).delete()
    db.commit()
    return JSONResponse({"status": "success", "message": "Historique supprimé avec succès."})


@router.get("/api/chat/documents")
async def get_shared_documents(request: Request, db: Session = Depends(get_db)):
    """List shared documents."""
    get_current_user(request)
    docs = db.query(SharedDocument).order_by(SharedDocument.uploaded_at.desc()).all()
    return [{
        "id": doc.id,
        "title": doc.title,
        "description": doc.description,
        "file_size": doc.file_size,
        "uploaded_at": doc.uploaded_at.strftime("%d/%m/%Y")
    } for doc in docs]


@router.get("/learner/document/download/{doc_id}")
async def download_document(request: Request, doc_id: int, db: Session = Depends(get_db)):
    """Download shared document."""
    get_current_user(request)
    doc = db.query(SharedDocument).filter(SharedDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document non trouvé")
    
    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Fichier introuvable sur le serveur")

    return FileResponse(
        path=doc.file_path,
        filename=os.path.basename(doc.file_path),
        media_type="application/octet-stream"
    )


# ── Admin Panel Interface (Trainer support) ───────────────────────────

@router.get("/admin/chat", response_class=HTMLResponse)
async def admin_chat_list(request: Request, active_user_id: int = None, db: Session = Depends(get_db)):
    """Display active chat conversations list and main support dashboard."""
    user = require_admin(request)
    
    # Get learners who have chat messages
    learner_ids = db.query(ChatMessage.user_id).group_by(ChatMessage.user_id).all()
    learner_ids = [r[0] for r in learner_ids]

    learners_list = []
    for l_id in learner_ids:
        db_user = db.query(User).filter(User.id == l_id).first()
        if db_user:
            # Get last message
            last_msg = db.query(ChatMessage).filter(
                ChatMessage.user_id == l_id
            ).order_by(ChatMessage.created_at.desc()).first()
            
            # Count unread messages (from learner)
            unread_count = db.query(ChatMessage).filter(
                ChatMessage.user_id == l_id,
                ChatMessage.sender == "learner",
                ChatMessage.is_read == False
            ).count()

            learners_list.append({
                "user": db_user,
                "last_message": last_msg,
                "unread_count": unread_count
            })

    # Sort learners_list: unread messages first, then by last message time
    learners_list.sort(
        key=lambda x: (x["unread_count"] > 0, x["last_message"].created_at if x["last_message"] else datetime.min),
        reverse=True
    )

    # Active conversation thread
    active_thread = None
    if active_user_id:
        active_learner = db.query(User).filter(User.id == active_user_id).first()
        if active_learner:
            # Mark all as read
            db.query(ChatMessage).filter(
                ChatMessage.user_id == active_user_id,
                ChatMessage.sender == "learner"
            ).update({"is_read": True})
            db.commit()

            messages = db.query(ChatMessage).filter(
                ChatMessage.user_id == active_user_id
            ).order_by(ChatMessage.created_at.asc()).all()
            
            active_thread = {
                "user": active_learner,
                "messages": messages
            }

    return templates.TemplateResponse("admin/chat.html", {
        "request": request,
        "user": user,
        "learners_list": learners_list,
        "active_thread": active_thread
    })


@router.post("/admin/chat/{user_id}/reply")
async def admin_chat_reply(
    request: Request,
    user_id: int,
    message: str = Form(...),
    db: Session = Depends(get_db)
):
    """Send a reply to the student from the formateur."""
    require_admin(request)
    
    reply_msg = ChatMessage(
        user_id=user_id,
        sender="trainer",
        message=message.strip(),
        is_read=True
    )
    db.add(reply_msg)
    db.commit()

    return RedirectResponse(url=f"/admin/chat?active_user_id={user_id}", status_code=302)


@router.get("/admin/documents", response_class=HTMLResponse)
async def admin_documents_list(request: Request, db: Session = Depends(get_db)):
    """List and manage shared documents."""
    user = require_admin(request)
    documents = db.query(SharedDocument).order_by(SharedDocument.uploaded_at.desc()).all()

    return templates.TemplateResponse("admin/documents.html", {
        "request": request,
        "user": user,
        "documents": documents
    })


@router.post("/admin/documents/upload")
async def admin_upload_document(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    document_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload a new training document."""
    require_admin(request)

    if document_file and document_file.filename:
        os.makedirs("static/uploads/documents", exist_ok=True)
        filename = document_file.filename
        filepath = os.path.join("static/uploads/documents", filename)

        # Make filename unique if it already exists
        if os.path.exists(filepath):
            base, ext = os.path.splitext(filename)
            filename = f"{base}_{uuid.uuid4().hex[:6]}{ext}"
            filepath = os.path.join("static/uploads/documents", filename)

        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(document_file.file, buffer)

        # Calculate file size
        size_bytes = os.path.getsize(filepath)
        if size_bytes < 1024:
            size_str = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            size_str = f"{size_bytes / 1024:.1f} KB"
        else:
            size_str = f"{size_bytes / (1024 * 1024):.1f} MB"

        new_doc = SharedDocument(
            title=title,
            description=description,
            file_path=filepath,
            file_size=size_str
        )
        db.add(new_doc)
        db.commit()

        return RedirectResponse(url="/admin/documents?success=created", status_code=302)

    return RedirectResponse(url="/admin/documents?error=empty_file", status_code=302)


@router.post("/admin/documents/{doc_id}/delete")
async def admin_delete_document(request: Request, doc_id: int, db: Session = Depends(get_db)):
    """Delete a shared document."""
    require_admin(request)
    doc = db.query(SharedDocument).filter(SharedDocument.id == doc_id).first()
    if doc:
        # Delete local file
        if os.path.exists(doc.file_path):
            try:
                os.remove(doc.file_path)
            except Exception:
                pass
        db.delete(doc)
        db.commit()
        return RedirectResponse(url="/admin/documents?success=deleted", status_code=302)

    return RedirectResponse(url="/admin/documents?error=not_found", status_code=302)


@router.get("/admin/feedbacks", response_class=HTMLResponse)
async def admin_feedbacks_list(request: Request, db: Session = Depends(get_db)):
    """List tool improvement suggestions."""
    user = require_admin(request)
    feedbacks = db.query(Feedback).order_by(Feedback.created_at.desc()).all()

    return templates.TemplateResponse("admin/feedbacks.html", {
        "request": request,
        "user": user,
        "feedbacks": feedbacks
    })


@router.post("/admin/feedbacks/{feedback_id}/status")
async def admin_update_feedback_status(
    request: Request,
    feedback_id: int,
    status: str = Form(...),
    db: Session = Depends(get_db)
):
    """Change the review status of feedback."""
    require_admin(request)
    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if feedback:
        feedback.status = status
        db.commit()
        return RedirectResponse(url="/admin/feedbacks?success=updated", status_code=302)

    return RedirectResponse(url="/admin/feedbacks?error=not_found", status_code=302)
