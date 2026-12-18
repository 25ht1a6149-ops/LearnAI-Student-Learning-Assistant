

from datetime import date, timedelta
from math import floor

import json
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from backend.database.database import get_db
from backend.models.user import User
from backend.models.study_plan import StudyPlan
from backend.core.dependencies import get_current_user
from backend.core.rate_limit import limiter


router = APIRouter()


# =========================================
# PLANNER REQUEST
# =========================================

class PlannerRequest(BaseModel):
    subject: str = Field(min_length=2, max_length=120)
    topics: list[str] = Field(min_length=1, max_length=50)

    start_date: date = Field(default_factory=date.today)
    exam_date: date

    hours_per_day: float = Field(
        default=2,
        gt=0,
        le=12
    )


# =========================================
# HELPER FUNCTIONS
# =========================================

def format_hours(minutes: int) -> str:
    return f"{minutes / 60:.2f}"


def clean_topics(raw_topics):

    topics = []
    seen = set()

    for topic in raw_topics:

        topic = topic.strip()

        if not topic:
            continue

        if topic.lower().startswith("subject:"):
            continue

        if topic.lower() in ["topics:", "topics"]:
            continue

        normalized = topic.lower()

        if normalized not in seen:
            seen.add(normalized)
            topics.append(topic)

    return topics


def distribute_topics(topics, available_days):

    daily_topics = [[] for _ in range(available_days)]

    if not topics:
        return daily_topics

    for index, topic in enumerate(topics):

        day_index = min(
            index * available_days // len(topics),
            available_days - 1
        )

        daily_topics[day_index].append(topic)

    return daily_topics


def format_topic_list(topics, empty_label="—"):

    if not topics:
        return empty_label

    return ", ".join(topics)


# =========================================
# GENERATE STUDY PLAN
# =========================================

def generate_study_plan(data: PlannerRequest):

    subject = data.subject.strip()

    if not subject:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid subject."
        )

    topics = clean_topics(data.topics)

    if not topics:
        raise HTTPException(
            status_code=400,
            detail="Please enter at least one valid topic."
        )

    start_date = data.start_date
    exam_date = data.exam_date

    if exam_date < start_date:
        raise HTTPException(
            status_code=400,
            detail="Exam date cannot be before start date."
        )

    available_days = (exam_date - start_date).days

    if available_days < 1:
        raise HTTPException(
            status_code=400,
            detail=(
                "Please select at least one preparation "
                "day before the exam."
            )
        )

    total_minutes = round(data.hours_per_day * 60)

    if total_minutes < 1:
        raise HTTPException(
            status_code=400,
            detail="Daily study time must be at least one minute."
        )

    # Reserve the final preparation day for revision.
    # If only one preparation day exists, use it for all activities.
    content_days = (
        available_days - 1
        if available_days > 1
        else 1
    )

    daily_topics = distribute_topics(
        topics,
        content_days
    )

    rows = []

    # =====================================
    # DAILY TIMETABLE
    # =====================================

    for day_number in range(available_days):

        current_date = start_date + timedelta(
            days=day_number
        )

        today_topics = (
            daily_topics[day_number]
            if day_number < content_days
            else []
        )

        # Topics studied before today
        previous_topics = []

        for previous_day in range(
            min(day_number, content_days)
        ):
            previous_topics.extend(
                daily_topics[previous_day]
            )

        # =================================
        # FINAL PREPARATION DAY
        # =================================

        is_final_day = (
            day_number == available_days - 1
        )

        is_revision_only_day = (
            not today_topics
        )

        # =================================
        # TIME DISTRIBUTION
        # =================================

        if available_days == 1:

            # Only one preparation day available
            study_minutes = floor(
                total_minutes * 0.20
            )

            revision_minutes = floor(
                total_minutes * 0.50
            )

            practice_minutes = (
                total_minutes
                - study_minutes
                - revision_minutes
            )

            session_type = "Study + Revision + Practice"

        elif is_final_day:

            # Final revision and mock test
            study_minutes = 0

            revision_minutes = floor(
                total_minutes * 0.65
            )

            practice_minutes = (
                total_minutes - revision_minutes
            )

            session_type = "Final Revision + Mock Test"

        elif is_revision_only_day:

            # Extra days are used for revision and practice
            study_minutes = 0

            revision_minutes = floor(
                total_minutes * 0.65
            )

            practice_minutes = (
                total_minutes - revision_minutes
            )

            session_type = "Revision + Practice"

        else:

            # Normal topic-learning day
            study_minutes = floor(
                total_minutes * 0.60
            )

            revision_minutes = floor(
                total_minutes * 0.20
            )

            practice_minutes = (
                total_minutes
                - study_minutes
                - revision_minutes
            )

            session_type = "Study + Revision + Practice"

        # =================================
        # REVISION TOPICS
        # =================================

        if is_final_day:

            revision_topics = topics

            revision_description = (
                "Final revision of all topics: "
                + format_topic_list(topics)
            )

        elif previous_topics:

            revision_topics = list(dict.fromkeys(
                previous_topics
            ))

            revision_description = (
                "Revise previously studied topics: "
                + format_topic_list(revision_topics)
            )

        else:

            revision_topics = today_topics

            if revision_topics:

                revision_description = (
                    "Quick recap of today's topics: "
                    + format_topic_list(revision_topics)
                )

            else:

                revision_topics = topics

                revision_description = (
                    "Revise important concepts and key points: "
                    + format_topic_list(topics)
                )

        # =================================
        # CREATE SESSIONS
        # =================================

        sessions = []

        if study_minutes > 0:

            sessions.append({
                "type": "Study",
                "duration_minutes": study_minutes,
                "description": (
                    "Learn new topics: "
                    + format_topic_list(today_topics)
                )
            })

        if revision_minutes > 0:

            sessions.append({
                "type": "Revision",
                "duration_minutes": revision_minutes,
                "description": revision_description
            })

        if practice_minutes > 0:

            if is_final_day:

                practice_description = (
                    "Attempt a mock test and review mistakes."
                )

            elif is_revision_only_day:

                practice_description = (
                    "Solve previous exam questions, "
                    "practice important questions and "
                    "improve weak areas."
                )

            else:

                practice_description = (
                    "Solve questions, exercises and "
                    "self-assessment tests."
                )

            sessions.append({
                "type": "Practice",
                "duration_minutes": practice_minutes,
                "description": practice_description
            })

        daily_total = sum(
            session["duration_minutes"]
            for session in sessions
        )

        rows.append({

            "date": str(current_date),

            "day": current_date.strftime("%A"),

            "topics": today_topics,

            "revision_topics": revision_topics,

            "study": study_minutes,

            "revision": revision_minutes,

            "practice": practice_minutes,

            "total": daily_total,

            "session_type": session_type,

            "sessions": sessions

        })

    # =====================================
    # EXAM DAY
    # =====================================

    exam_revision = 30

    exam_row = {

        "date": str(exam_date),

        "day": exam_date.strftime("%A"),

        "topics": ["All important topics"],

        "revision_topics": topics,

        "study": 0,

        "revision": exam_revision,

        "practice": 0,

        "total": exam_revision,

        "session_type": "Exam Day - Light Revision",

        "sessions": [

            {
                "type": "Light Revision",

                "duration_minutes": exam_revision,

                "description": (
                    "Revise important definitions, "
                    "formulas and key points. "
                    "Stay relaxed and prepare for the exam."
                )
            }

        ]

    }

    rows.append(exam_row)

    # =====================================
    # BUILD TIMETABLE
    # =====================================

    plan = f"""# AI STUDY PLANNER

## Student Details

- Subject: {subject}
- Start Date: {start_date}
- Exam Date: {exam_date}
- Preparation Days: {available_days}
- Daily Study Hours: {data.hours_per_day}
- Total Topics: {len(topics)}

## Topics

"""

    for index, topic in enumerate(topics, 1):
        plan += f"{index}. {topic}\n"

    plan += """

## DAY-WISE STUDY TIMETABLE

| Date | Day | Study Topics | Revision Topics | Study | Revision | Practice | Total |
|---|---|---|---|---:|---:|---:|---:|
"""

    for row in rows:

        plan += (
            f"| {row['date']} "
            f"| {row['day']} "
            f"| {format_topic_list(row['topics'], 'Revision day')} "
            f"| {format_topic_list(row['revision_topics'])} "
            f"| {format_hours(row['study'])} "
            f"| {format_hours(row['revision'])} "
            f"| {format_hours(row['practice'])} "
            f"| {format_hours(row['total'])} |\n"
        )

    # =====================================
    # DETAILED DAILY SESSIONS
    # =====================================

    plan += "\n## DETAILED DAILY SESSIONS\n"

    for row in rows:

        plan += (
            f"\n### {row['date']} - {row['day']}\n"
        )

        plan += (
            f"**Session Type:** {row['session_type']}\n\n"
        )

        for session in row["sessions"]:

            plan += (
                f"- **{session['type']}** "
                f"({format_hours(session['duration_minutes'])} hours): "
                f"{session['description']}\n"
            )

    # =====================================
    # STUDY STRATEGY
    # =====================================

    plan += """

## REVISION STRATEGY

1. Revise previously studied topics every day.
2. Review important concepts using short notes.
3. Practice questions after completing each topic.
4. Use extra preparation days for revision and practice.
5. Use the final preparation day for complete revision.
6. Attempt a mock test before the examination.

## IMPORTANT STUDY TIPS

- Follow the daily timetable consistently.
- Take short breaks between study sessions.
- Avoid studying continuously without breaks.
- Use active recall to remember concepts.
- Practice previous examination questions.
- Sleep properly before the examination.

## EXAM DAY INSTRUCTIONS

- Revise important definitions and formulas.
- Avoid starting completely new topics.
- Keep all required examination materials ready.
- Stay calm and confident.
- Get enough rest.

"""

    return plan, rows, available_days, topics


# =========================================
# API ENDPOINT
# =========================================

@router.post("/generate")
@limiter.limit("5/minute")
def create_study_plan(
    request: Request,
    data: PlannerRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        study_plan, rows, available_days, topics = generate_study_plan(data)
        topics_json = json.dumps(topics, ensure_ascii=False)
        record = db.query(StudyPlan).filter(
            StudyPlan.user_id == current_user.id,
            StudyPlan.subject == data.subject.strip(),
            StudyPlan.start_date == str(data.start_date),
            StudyPlan.exam_date == str(data.exam_date),
            StudyPlan.topics_json == topics_json,
        ).order_by(StudyPlan.id.desc()).first()
        if record is None:
            record = StudyPlan(user_id=current_user.id, subject=data.subject.strip(),
                start_date=str(data.start_date), exam_date=str(data.exam_date),
                hours_per_day=str(data.hours_per_day), topics_json=topics_json,
                timetable_json=json.dumps(rows, ensure_ascii=False), study_plan=study_plan,
                statuses_json="{}")
            db.add(record)
        else:
            # Reuse the matching plan instead of creating duplicate records.
            record.hours_per_day = str(data.hours_per_day)
            record.timetable_json = json.dumps(rows, ensure_ascii=False)
            record.study_plan = study_plan
        db.commit()
        db.refresh(record)
        return {
            "plan_id": record.id,
            "message": "Study plan generated and saved successfully",
            "subject": data.subject.strip(),
            "start_date": str(data.start_date),
            "exam_date": str(data.exam_date),
            "available_days": available_days,
            "daily_study_hours": data.hours_per_day,
            "topics": topics,
            "total_topics": len(topics),
            "revision_enabled": True,
            "exam_day_revision_minutes": 30,
            "timetable": rows,
            "study_plan": study_plan,
        }
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not generate or save the study plan. Please try again.")


@router.get("/latest")
def get_latest_study_plan(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.query(StudyPlan).filter(StudyPlan.user_id == current_user.id).order_by(StudyPlan.created_at.desc(), StudyPlan.id.desc()).first()
    if not record:
        return {"status": "success", "plan": None}
    try:
        timetable = json.loads(record.timetable_json)
        topics = json.loads(record.topics_json)
        statuses = json.loads(record.statuses_json or "{}")
    except (TypeError, json.JSONDecodeError):
        raise HTTPException(status_code=500, detail="Saved study plan is corrupted.")
    for row in timetable:
        row["status"] = statuses.get(row.get("date"), "Upcoming")
    return {"status": "success", "plan_id": record.id, "subject": record.subject, "start_date": record.start_date, "exam_date": record.exam_date, "available_days": max(0, (date.fromisoformat(record.exam_date)-date.fromisoformat(record.start_date)).days), "daily_study_hours": float(record.hours_per_day), "topics": topics, "timetable": timetable, "study_plan": record.study_plan}


class PlanStatusRequest(BaseModel):
    date: str
    status: str = Field(pattern="^(Upcoming|In Progress|Completed)$")


@router.patch("/{plan_id}/status")
def update_plan_status(
    plan_id: int,
    data: PlanStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.query(StudyPlan).filter(StudyPlan.id == plan_id, StudyPlan.user_id == current_user.id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Study plan not found.")
    try:
        statuses = json.loads(record.statuses_json or "{}")
    except json.JSONDecodeError:
        statuses = {}
    statuses[data.date] = data.status
    record.statuses_json = json.dumps(statuses)
    db.commit()
    return {"status": "success", "date": data.date, "task_status": data.status}
