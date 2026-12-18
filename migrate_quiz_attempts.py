from sqlalchemy import inspect, text
from backend.database.database import engine

inspector = inspect(engine)
columns = {column['name'] for column in inspector.get_columns('quiz_attempts')}

migrations = {
    'submitted_answers': 'ALTER TABLE quiz_attempts ADD COLUMN submitted_answers TEXT NULL',
    'score': 'ALTER TABLE quiz_attempts ADD COLUMN score INTEGER NULL',
    'percentage': 'ALTER TABLE quiz_attempts ADD COLUMN percentage FLOAT NULL',
    'submitted_at': 'ALTER TABLE quiz_attempts ADD COLUMN submitted_at DATETIME NULL',
}

with engine.begin() as connection:
    for column, sql in migrations.items():
        if column not in columns:
            connection.execute(text(sql))
            print(f'Added column: {column}')
        else:
            print(f'Already exists: {column}')

print('Quiz attempts database migration completed.')
