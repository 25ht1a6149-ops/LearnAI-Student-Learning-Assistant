import json
from pathlib import Path
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.database.database import get_db
from backend.models.user import User
from backend.models.quiz_attempt import QuizAttempt
from backend.core.dependencies import get_current_user
from backend.core.rate_limit import limiter
from backend.api.documents import extract_pdf_text
from backend.core.quiz_generator import generate_quiz

router = APIRouter()

class QuizRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    num_questions: int = Field(default=5, ge=1, le=20)

class QuizSubmitRequest(BaseModel):
    quiz_id: int = Field(gt=0)
    answers: list = Field(min_length=1, max_length=20)


def answer_index(question):
    options = question.get("options", [])
    if isinstance(options, dict):
        options = [f"{k}. {v}" for k, v in options.items()]
    correct = str(question.get("correct_answer", "")).strip().lower()
    for i, option in enumerate(options):
        value = str(option).strip().lower()
        if value == correct or value.startswith(correct + ".") or value.startswith(correct + ")") or value.startswith(correct + " "):
            return i
    if len(correct) == 1 and correct in "abcd":
        idx = ord(correct) - ord("a")
        return idx if 0 <= idx < len(options) else -1
    return next((i for i, option in enumerate(options) if str(option).strip().lower() == correct), -1)


@router.post("/generate")
@limiter.limit("3/minute")
def create_quiz(request: Request, data: QuizRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    filename = Path(data.filename).name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")
    pdf_text = extract_pdf_text(filename, current_user)
    result = generate_quiz(pdf_text, data.num_questions)
    if not isinstance(result, dict) or result.get("error"):
        detail = result.get("error") if isinstance(result, dict) else None
        raise HTTPException(status_code=502, detail=detail or "Quiz generation failed.")
    questions = result.get("questions")
    if not isinstance(questions, list) or len(questions) != data.num_questions:
        raise HTTPException(status_code=500, detail="Generated question count does not match requested count.")
    for i, q in enumerate(questions, 1):
        if not isinstance(q, dict) or not all(k in q for k in ("question", "options", "correct_answer", "explanation")):
            raise HTTPException(status_code=500, detail=f"Question {i} has missing or invalid fields.")
        if not isinstance(q["question"], str) or not q["question"].strip() or not isinstance(q["options"], (dict, list)) or not isinstance(q["correct_answer"], str) or not isinstance(q["explanation"], str):
            raise HTTPException(status_code=500, detail=f"Question {i} has invalid fields.")
    try:
        record = QuizAttempt(user_id=current_user.id, filename=filename, total_questions=len(questions), questions=json.dumps(questions, ensure_ascii=False))
        db.add(record); db.commit(); db.refresh(record)
    except SQLAlchemyError as exc:
        db.rollback(); print("QUIZ DATABASE ERROR:", str(exc))
        raise HTTPException(status_code=500, detail="Quiz generated, but database saving failed.")
    return {"status":"success", "message":"Quiz generated and saved successfully.", "quiz_id":record.id, "filename":filename, "total_questions":len(questions), "questions":questions}


@router.post("/submit")
def submit_quiz(data: QuizSubmitRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    quiz = db.query(QuizAttempt).filter(QuizAttempt.id == data.quiz_id, QuizAttempt.user_id == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    if quiz.submitted_at:
        raise HTTPException(status_code=409, detail="This quiz has already been submitted.")
    try:
        questions = json.loads(quiz.questions)
    except (json.JSONDecodeError, TypeError):
        raise HTTPException(status_code=500, detail="Saved quiz data is corrupted.")
    if len(data.answers) != len(questions):
        raise HTTPException(status_code=400, detail="Answer count does not match quiz question count.")
    saved_answers = []
    score = 0
    for i, (question, answer) in enumerate(zip(questions, data.answers)):
        selected = answer.get("selected_index") if isinstance(answer, dict) else answer
        if selected is not None:
            try: selected = int(selected)
            except (TypeError, ValueError): raise HTTPException(status_code=400, detail=f"Invalid answer for question {i+1}.")
            if selected < 0 or selected >= len(question.get("options", [])):
                raise HTTPException(status_code=400, detail=f"Invalid option for question {i+1}.")
            correct_idx = answer_index(question)
            is_correct = correct_idx >= 0 and selected == correct_idx
            if is_correct: score += 1
        else:
            is_correct = False
        saved_answers.append({"selected_index":selected, "is_correct":is_correct})
    total = len(questions)
    percentage = round(score / total * 100, 2) if total else 0
    try:
        quiz.submitted_answers = json.dumps(saved_answers)
        quiz.score = score
        quiz.percentage = percentage
        quiz.submitted_at = datetime.utcnow()
        db.commit(); db.refresh(quiz)
    except SQLAlchemyError as exc:
        db.rollback(); print("QUIZ SUBMIT ERROR:", str(exc))
        raise HTTPException(status_code=500, detail="Could not save quiz submission.")
    return {"status":"success", "quiz_id":quiz.id, "score":score, "total":total, "percentage":percentage, "answered":sum(a["selected_index"] is not None for a in saved_answers), "submitted_at":quiz.submitted_at.isoformat()}


@router.get("/history")
def get_quiz_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    quizzes = db.query(QuizAttempt).filter(QuizAttempt.user_id == current_user.id).order_by(QuizAttempt.created_at.desc()).all()
    return {"status":"success", "total":len(quizzes), "quizzes":[{"quiz_id":q.id,"filename":q.filename,"total_questions":q.total_questions,"score":q.score,"percentage":q.percentage,"submitted_at":q.submitted_at.isoformat() if q.submitted_at else None,"created_at":q.created_at.isoformat() if q.created_at else None,"is_submitted":q.submitted_at is not None} for q in quizzes]}


@router.get("/history/{quiz_id}")
def get_quiz_details(quiz_id:int, db:Session=Depends(get_db), current_user:User=Depends(get_current_user)):
    quiz = db.query(QuizAttempt).filter(QuizAttempt.id==quiz_id, QuizAttempt.user_id==current_user.id).first()
    if not quiz: raise HTTPException(status_code=404, detail="Quiz not found.")
    try:
        questions=json.loads(quiz.questions)
        answers=json.loads(quiz.submitted_answers) if quiz.submitted_answers else []
    except (json.JSONDecodeError, TypeError): raise HTTPException(status_code=500, detail="Saved quiz data is corrupted.")
    for i,q in enumerate(questions):
        q["selected_index"] = answers[i].get("selected_index") if i < len(answers) else None
        q["is_correct"] = answers[i].get("is_correct", False) if i < len(answers) else False
    return {"status":"success","quiz_id":quiz.id,"filename":quiz.filename,"total_questions":quiz.total_questions,"score":quiz.score,"percentage":quiz.percentage,"submitted_at":quiz.submitted_at.isoformat() if quiz.submitted_at else None,"created_at":quiz.created_at.isoformat() if quiz.created_at else None,"is_submitted":quiz.submitted_at is not None,"questions":questions}


@router.delete("/history/{quiz_id}")
def delete_quiz(quiz_id:int, db:Session=Depends(get_db), current_user:User=Depends(get_current_user)):
    quiz=db.query(QuizAttempt).filter(QuizAttempt.id==quiz_id,QuizAttempt.user_id==current_user.id).first()
    if not quiz: raise HTTPException(status_code=404,detail="Quiz not found.")
    try: db.delete(quiz); db.commit()
    except SQLAlchemyError as exc:
        db.rollback(); print("QUIZ DELETE ERROR:",str(exc)); raise HTTPException(status_code=500,detail="Could not delete quiz.")
    return {"status":"success","message":"Quiz deleted successfully.","quiz_id":quiz_id}
