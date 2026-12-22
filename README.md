# Resume Mate (local desktop app)

Resume Mate is a local PySide6 desktop app for job intake, queue processing, saved draft versions, and Excel export. It uses SQLite under `%USERPROFILE%\.resume-mate\resume_mate.sqlite3`; verified candidate Markdown facts live in `knowledge_base/` and are loaded from there for generation.

## Run on Windows

1. Install Python 3.11 or newer.
2. In PowerShell, from this folder run `py -m venv .venv`, then `.\.venv\Scripts\Activate.ps1`.
3. Install packages with `python -m pip install -r requirements.txt`.
4. Start with `python resume_mate.py` (or `python -m resume_mate`).
5. Open **Settings** in the app, paste each Gemini API key, and choose **Add key**. Choose a model name if you want to change the default `gemini-2.5-flash`.

The main window has a compact top page bar for Jobs and Settings. The Jobs page contains the stage filter, date range, job table (including added date), and the job actions. Select a row to edit or delete it; double click also opens the job editor. Add any number of application question and answer pairs with **+ Add question**. Gemini is prompted to answer each question separately in the generated draft. Processed jobs can be viewed, exported individually as Word, regenerated with an instruction, and exported to Excel. Each regeneration creates another retained version. Delete a draft version from its draft viewer.

## Project structure

```text
resume_mate/
  models/                 Job, draft, and application-question records
  services/
    credentials.py        OS keychain access
    gemini/               Gemini client and knowledge-base prompt context
    processing/           Background job worker
    exports/              Word and Excel output
  ui/
    jobs/                 Job form and repeatable question fields
    stages/               Queue, Processing, and Processed views
    drafts/               Draft history and Word export dialog
    settings/             Gemini key/model settings dialog
    main_window.py        App shell and cross-feature coordination
  database.py             Engine, sessions, initialization/migration
  settings.py             Non-secret preferences
  __main__.py             Application startup
resume_mate.py  Desktop app launcher
```

Each UI feature has a focused module; stage-specific views live in separate folders. Add stage-specific behavior in that stage's `view.py`, shared table behavior in `ui/stages/table.py`, and cross-stage orchestration in `ui/main_window.py`. Keep Gemini/network logic outside Qt widgets under `services/gemini/`.

Gemini secrets are stored in the operating system credential store via `keyring`; the app settings file contains only key labels and the selected model. If the OS keychain is unavailable, the app reports that and does not save the secret in plaintext.

## Current module scope

Gemini now returns validated JSON using the automation guide resume structure: `summary`, `education`, `experience`, `projects`, `certifications`, and `skills`. The response also has `cover_letter_html` (one simple HTML field) and `application_answers` (separate question/answer objects). Resume JSON is populated into `templates/resume_template.docx`; if the template is missing, the app creates a starter template with the required placeholders. You can choose another resume template in Settings -> Storage. Generated resume and cover letter files are stored under the configured generated files folder, in a company/role/version subfolder, and the draft viewer opens them directly. Cover-letter HTML conversion supports paragraphs, bold, italics, line breaks, and bullet lists. Gemini key rotation moves to another configured key after rate-limit or transient service failures; it cannot increase account or project-wide quota.

The structured pipeline is split across `services/generation/schema.py`, `services/gemini/client.py`, `services/documents/resume_word.py`, `services/documents/html_word.py`, and `services/documents/pipeline.py` so schema validation, AI requests, and document rendering stay separate. Gemini output is checked recursively against the response schema, including each object inside array fields.

Database schema changes are tracked with Alembic revisions in `migrations/`. On startup, databases from earlier releases are aligned to the current baseline before later revisions are applied. Add future schema changes as new Alembic revisions.

Generation and regeneration prompt templates can be edited in **Settings -> Prompts**. Supported variables are shown in that tab. The response schema is still enforced by the application independently of prompt text. Prompt values are saved in `settings.json`.

## Gmail email draft stage

The Jobs table has a **Create Gmail draft** action for a processed job. It uses the latest generated cover-letter HTML as the email body and attaches that version's generated resume as a PDF. Email drafts appear on the **Email drafts** page, where row actions let you send, delete, inspect the email, or view its related job. Sent emails remain visible in the page's status filter. Sending requires explicit confirmation in the UI. PDF conversion uses `docx2pdf` and requires Microsoft Word on Windows.

To connect Gmail, create an OAuth client in Google Cloud as a **Desktop app**, enable the Gmail API, download the client JSON, then choose it in **Settings -> Gmail** and click **Connect Google account**. Complete Google's sign-in/consent flow in the opened browser. The OAuth token is kept in `%USERPROFILE%\\.resume-mate\\gmail_token.json`; OAuth client JSON and token files are ignored by Git. Install new dependencies after pulling this feature with `python -m pip install -r requirements.txt`.
