# LearnAI – Update Report (Chat History + Profile)

## Changes made
- Added `source_feature` and `source_context` metadata to chat-history records.
- Added safe additive SQLite migration for those two columns. Existing rows receive the default source `askAI`; no rows are deleted.
- AI Teacher conversations continue to be saved as `askAI`.
- Ask PDF questions now save to the same user-owned chat-history system with the source PDF filename.
- Chat History cards show the source feature and PDF context.
- Opening an AI Teacher history item navigates to AI Teacher and restores its transcript.
- Opening an Ask PDF history item navigates to Ask PDF and restores its transcript and PDF selection context.
- Ask PDF follow-up questions reuse a separate feature-specific chat ID so Ask PDF and AI Teacher conversations do not mix.
- Replaced the editable Profile form with a read-only account overview showing the signed-in user's details in a ChatGPT-inspired profile layout.

## Local static checks
- Python source syntax compilation: PASS (43 Python files).
- Frontend JavaScript syntax (`node --check`): PASS.
- FastAPI application import: NOT TESTED in this environment because the runtime lacks the `slowapi` dependency. Install the project's `requirements.txt` in the project's virtual environment before running.
- Browser interaction / refresh / real Ollama generation: NOT TESTED here. Must be verified on the user's Windows machine.

## Manual verification
1. Start Ollama and the FastAPI server.
2. Log in and open AI Teacher. Ask two questions. Open Chat History and select that conversation; it should reopen in AI Teacher.
3. Open Ask PDF, select a PDF and ask two questions. Open Chat History and select that conversation; it should reopen in Ask PDF with the same transcript and PDF selected.
4. Refresh the browser and repeat the history open test.
5. Open Profile. Confirm account details are displayed and no edit/save form is shown.
6. Confirm older history rows still appear. Older rows without source metadata are treated as AI Teacher conversations.

## Important
Static checks do not prove end-to-end behavior. Real browser, database migration, authentication and Ollama tests remain pending on the target machine.
