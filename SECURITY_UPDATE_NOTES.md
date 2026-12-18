# Security update

## Changes made
- Added IP-based rate limits to register, login, Google login, AI chat, PDF upload/ask/notes, quiz generation, and study-plan generation.
- Added request-size/field-length validation to chat, PDF, login, Google credential, notes, and planner inputs.
- Changed PDF uploads to stream in 1 MB chunks and stop at 20 MB instead of reading the entire file into memory first.
- Added a PDF page-count ceiling of 300 pages.
- Kept per-user PDF ownership checks and added safer generic error messages for PDF/AI/note/planner failures.
- Added security response headers.
- Added SQLite database files to `.gitignore`.
- Removed the real `.env`, local SQLite database, and uploaded PDFs from this distributable archive to avoid sharing credentials and personal data.

## Important before running
1. Keep your original `student_assistant.db` and `uploads/` folder; this archive intentionally excludes their contents.
2. Keep your existing `.env` locally only long enough to replace exposed secrets. Do not upload or share it again.
3. Generate a new `JWT_SECRET_KEY` and update `.env`. You will need to sign in again after changing it.
4. If the `OPENAI_API_KEY` in the uploaded `.env` was real, revoke it in your OpenAI API account and create a new one only if needed.
5. Run `pip install -r requirements.txt` in your activated virtual environment before starting the server.
