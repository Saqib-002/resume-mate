# Resume Mate

Resume Mate is a Windows desktop app for organizing job applications and creating tailored resume and cover-letter drafts. It keeps job records and draft history locally, uses Gemini to generate structured content from your candidate facts, and builds Word documents from a template you control.

## What you can do

- Track job roles, companies, descriptions, application status, recipient email, and application questions.
- Queue jobs for Gemini generation and save multiple versions for each job.
- Create a tailored resume, optional cover letter, and separate answers to application questions.
- Customize the resume template and field formatting, then rebuild a saved resume from its stored response without another Gemini request.
- Export job records to Excel.
- Connect Gmail to create and send application drafts with the generated resume attached as a PDF.

## Download and install

Download the Windows installer from the [latest release](https://github.com/Saqib-002/resume-mate/releases/latest).

1. Download the `ResumeMate-Setup-<version>-x64.exe` file.
2. Run the installer and follow the setup wizard.
3. Launch Resume Mate from the Start Menu.

The installer supports 64-bit Windows 10 and 11. Python is not required for the installed app.

### Requirements

- A Gemini API key for resume generation
- Microsoft Word on Windows for PDF conversion when attaching a resume to Gmail (optional)
- A Google OAuth Desktop client JSON for Gmail integration (optional)

### Updating

Close Resume Mate and run the latest installer. Your jobs, drafts, and settings are stored in your Windows user profile and are preserved during updates.

## Run from source

For development, install Python 3.11 or newer and open PowerShell in the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python resume_mate.py
```

You can also start the app with `python -m resume_mate`.

If PowerShell blocks virtual-environment activation, run the app using the environment’s interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe resume_mate.py
```

## Build the Windows installer

See [Windows installer build instructions](packaging/README.md) for PyInstaller and Inno Setup commands.

## First-time setup

### Add candidate facts

Create Markdown files with verified resume facts, then upload them in **Settings → Knowledge Base**. You can use multiple files to keep profile information, work history, projects, and skills organized. Review the facts before generation: the app asks Gemini to use these facts and not invent experience.

The installed app stores these files in `%USERPROFILE%\.resume-mate\knowledge_base`. When running from source, it uses the repository’s `knowledge_base/` folder, where candidate Markdown files are ignored by Git.

### Configure Gemini

In **Settings → Gemini**, add a Gemini API key and select a model. The app stores API keys in the operating system credential store; they are not written into the settings JSON. You can add more than one key and enable or disable saved keys.

Model availability, capacity, and API behavior can change. A temporary Gemini `503` means the service could not handle that request; retry later if it continues after the app’s retries.

### Set resume details and template

In **Settings → Config/UI → Resume config**, enter the name and contact details to place in the resume. The same name is used in the default generated filename.

The installed app copies the default Word template to `%USERPROFILE%\.resume-mate\templates\resume_template.docx`. When running from source, the default is `templates/resume_template.docx`. You can edit it in Word or choose another `.docx` template in **Settings → Storage**. Keep the placeholders that mark generated content, including:

```text
{{NAME}}
{{CONTACT_NUMBER}}
{{EMAIL}}
{{PORTFOLIO_LINK}}
{{GITHUB_LINK}}
{{LINKEDIN_LINK}}
{{TARGET_ROLE}}
{{SUMMARY}}
{{EDUCATION_LIST}}
{{EXPERIENCE_LIST}}
{{PROJECTS_LIST}}
{{CERTIFICATIONS_LIST}}
{{SKILLS_LIST}}
```

The name and contact placeholders are filled from Config/UI. The target role and section placeholders are filled from the saved structured generation. Generated section entries are rebuilt as Word paragraphs, so their style and indentation are controlled by the app’s Resume config options as well as the template’s paragraph styles.

### Set up Gmail (optional)

1. In Google Cloud, select or create a project and enable the Gmail API.
2. Configure the OAuth consent screen as required for your account.
3. Create an OAuth client ID with application type **Desktop app** and download its JSON file.
4. In **Settings → Gmail**, choose that JSON file and select **Connect Google account**.
5. Complete Google’s sign-in and consent flow.

The app requests Gmail compose and send permissions. It creates a Gmail draft first; sending is a separate action in the app and requires confirmation.

## Typical workflow

1. Select **Add job** and enter the role, company, job description, recipient email, cover-letter preference, and any application questions.
2. Start the queue. Resume Mate sends the job details, questions, and candidate facts to Gemini.
3. Review the processed job and its saved draft versions.
4. Open the generated resume or cover letter from the draft viewer.
5. If you changed the Word template or resume formatting, select a saved version and click **Rebuild resume from template**. This rebuilds the DOCX from that version’s stored response without calling Gemini.
6. Export jobs to Excel or, if Gmail is connected, create an email draft with the selected version’s resume attached as a PDF.

Regenerating a draft with an instruction uses Gemini and creates another saved version. Rebuilding the resume from the template does not create a new version.

## Resume formatting

**Settings → Config/UI** includes controls for field styling, line height, paragraph spacing, and indentation. Styling controls are grouped under Contact, Education, Experience, Projects, Certifications, and Technical skills. They control generated text runs and paragraphs, so changing a placeholder paragraph’s indentation alone may not affect generated content.

The app applies paragraph indentation to generated section entries. Bullet indentation has an additional offset and a separate marker-to-text gap. Summary indentation can be enabled or disabled.

## Data storage and privacy

By default, local application data is stored under `%USERPROFILE%\.resume-mate\`:

- `settings.json` — preferences and non-secret configuration
- `resume_mate.sqlite3` — jobs, questions, and saved draft content
- `output\` — generated Word files and converted PDFs
- `gmail_token.json` — Gmail authorization token, when Gmail is connected
- `knowledge_base\` — candidate fact files in the installed app
- `templates\` — editable default Word template in the installed app

You can change the settings file, database, output folder, and resume template in **Settings → Storage**. Uninstalling the app leaves your user profile data in place.

Generation sends the job role, company, recipient email, cover-letter choice, job description, application questions and provided answer context, candidate facts, and any regeneration instruction to Google’s Gemini API. Do not include information you do not want sent to that service. Gmail access is used only after you connect the account and invoke Gmail actions.

## Troubleshooting

### Gemini returns `503 Service Unavailable`

This is generally a temporary service-capacity error. The app retries some transient failures. Wait and try again if it persists. Adding more API keys does not necessarily resolve model overload.

### Generation says no candidate facts were found

Upload at least one non-empty `.md` file in **Settings → Knowledge Base**. The generation process requires candidate facts.

### A template change does not appear in a generated resume

Check **Settings → Storage** to confirm the app is using the template you edited. Then use **Rebuild resume from template** on a saved draft. Restart the app after installing a code update.

### Gmail PDF conversion fails

PDF conversion uses `docx2pdf` and Microsoft Word on Windows. Confirm Word is installed and available, then retry the Gmail draft action.

### A contact field or generated section is missing

Check that the corresponding template placeholder exists and that its value is set in Config/UI or in the candidate facts. Section data is generated from Gemini’s structured response and candidate facts.

## Known constraints

- The Windows installer targets 64-bit systems.
- Gemini generation requires network access and an enabled API key.
- PDF conversion for Gmail requires Microsoft Word on Windows.
- Generated content should be reviewed for accuracy before you use it in an application.

## License

This project is licensed under the [MIT License](LICENSE).
