
from sqlalchemy import inspect, text

from backend.database.database import Base, engine
from backend.models.user import User
from backend.models.chat_history import ChatHistory


def migrate_chat_history():

    # Create missing tables if required
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    columns = {
        column["name"]
        for column in inspector.get_columns("chat_history")
    }

    # Add user_id to existing database
    if "user_id" not in columns:

        with engine.begin() as connection:

            connection.execute(
                text(
                    "ALTER TABLE chat_history "
                    "ADD COLUMN user_id INTEGER "
                    "REFERENCES users(id)"
                )
            )

        print("user_id column added successfully.")

    else:

        print("user_id column already exists.")

    # Ensure user_id index exists
    with engine.begin() as connection:

        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS "
                "ix_chat_history_user_id "
                "ON chat_history (user_id)"
            )
        )

    print("Chat history migration completed successfully.")


if __name__ == "__main__":
    migrate_chat_history()
