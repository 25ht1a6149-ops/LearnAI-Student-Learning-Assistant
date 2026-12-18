from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Always resolve SQLite relative to this project, not the shell's current folder.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "student_assistant.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    future=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    # Import models before create_all so their tables are registered.
    from backend.models import user, chat_history, quiz_attempt, study_plan, study_note  # noqa: F401
    Base.metadata.create_all(bind=engine)
    # Safe additive migration for existing SQLite user tables.
    from sqlalchemy import inspect, text
    inspector = inspect(engine)
    if "chat_history" in inspector.get_table_names():
        existing_chat_columns = {column["name"] for column in inspector.get_columns("chat_history")}
        with engine.begin() as connection:
            if "source_feature" not in existing_chat_columns:
                connection.execute(text("ALTER TABLE chat_history ADD COLUMN source_feature VARCHAR(40) NOT NULL DEFAULT 'askAI'"))
            if "source_context" not in existing_chat_columns:
                connection.execute(text("ALTER TABLE chat_history ADD COLUMN source_context VARCHAR(255)"))
    if "users" in inspector.get_table_names():
        existing = {column["name"] for column in inspector.get_columns("users")}
        additions = {
            "phone": "VARCHAR(40)",
            "college": "VARCHAR(160)",
            "course": "VARCHAR(120)",
            "bio": "TEXT",
        }
        with engine.begin() as connection:
            for name, sql_type in additions.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE users ADD COLUMN {name} {sql_type}"))
