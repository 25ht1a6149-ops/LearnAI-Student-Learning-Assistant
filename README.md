# LearnAI – AI Student Learning Assistant

LearnAI is a FastAPI + HTML/CSS/JavaScript student assistant using local Ollama models and SQLite.

## Requirements

- Python 3.10+
- Ollama installed and running
- A local Ollama model (the current AI Teacher uses `qwen2.5:3b`; quiz and PDF notes use `llama3.2`)

Pull the models if they are not already installed:

```powershell
ollama pull qwen2.5:3b
ollama pull llama3.2
```

## Windows setup

Open PowerShell in this project folder (the folder containing `requirements.txt`):

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and replace `JWT_SECRET_KEY` with a unique random secret of at least 32 characters. Do not share the `.env` file publicly.

## Run

Start Ollama (if it is not already running):

```powershell
ollama serve
```

In another PowerShell window, from the project root:

```powershell
.\venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload
```

Open:

- LearnAI: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

Keep the server window open while using the site. Stop it with `Ctrl+C`.

## Data and persistence

- SQLite database: `student_assistant.db` in the project root.
- Uploaded PDFs: `uploads/` in the project root.
- Existing database tables and user records are retained. Startup creates new tables and applies additive profile-column migrations.
- Chats, quiz attempts, study notes, study plans, and profile fields are stored per user.

Back up `student_assistant.db` and `uploads/` before manually changing or replacing project files.

## Notes

- AI generation requires the Ollama service and the configured model to be available locally.
- Google sign-in is optional and requires a valid Google OAuth client ID in `.env`.
- Never expose the JWT secret or database file in a public repository.


## Recent UI update: Chat History and Profile

- Chat History entries now identify their source feature (AI Teacher or Ask PDF).
- Opening an AI Teacher conversation returns to the AI Teacher page.
- Opening an Ask PDF conversation returns to Ask PDF and restores its transcript and PDF context.
- Ask PDF questions are now saved as user-owned chat-history messages.
- Existing `chat_history` databases are migrated additively at startup with `source_feature` and `source_context` columns. Existing rows default to `askAI`; no existing chat rows are deleted.
- The Profile page is now a read-only account overview inspired by a clean ChatGPT-style account panel. It displays the signed-in user's name, email and available profile details without an Edit Profile form.

After replacing the project files, start the server from the project root with:

```powershell
.\venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload
```

The SQLite schema migration runs automatically when the backend starts.


## Security improvements

- Sensitive endpoints have IP-based rate limits (authentication, AI chat, PDF upload/processing, quiz generation and planner generation).
- PDF uploads are streamed to disk with a 20 MB limit, PDF signature validation and a 300-page processing limit.
- PDF access is restricted to the signed-in user's own uploaded files.
- User input lengths are validated and API errors avoid exposing internal exception details.
- Security response headers are enabled.
- Keep `.env`, `student_assistant.db`, and real uploaded PDFs private. The distributable ZIP intentionally does not include these local files.
- If a real API key or JWT secret was ever shared, revoke/rotate it and update the local `.env`.
