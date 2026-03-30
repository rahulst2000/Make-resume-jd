# AI Powered Resume Ranker

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Open%20App-1f6feb?style=for-the-badge)](https://make-resume-jd.onrender.com)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-Web%20App-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

AI Powered Resume Ranker is a Flask web application for screening resumes against a job description, comparing fit scores, spotting skill gaps, and generating tailored resume drafts from one workflow.

## Live App

Open the deployed application here:

[https://make-resume-jd.onrender.com](https://make-resume-jd.onrender.com)

## Demo

The app supports two main workflows:

- `Resume Ranking Studio`
  Upload multiple PDF or DOCX resumes, compare match scores, and export ranked results as CSV.
- `Resume Tailoring Lab`
  Paste a resume and job description to generate an `AI` or `Manual` editing draft.

Suggested demo flow:

1. Open the live app.
2. Paste a job description.
3. Upload one or more text-based resumes.
4. Review ranked matches and missing keywords.
5. Use the tailoring section to generate a revised resume draft.

## Features

- Rank multiple resumes against a single job description
- Extract text from PDF and DOCX files
- Use TF-IDF and cosine similarity for relevance scoring
- Highlight matched and missing keywords
- Visualize ranking results with multiple charts after scoring
- Generate AI-assisted or manual resume tailoring drafts
- Save ranking and tailoring sessions to SQLite
- Export ranked results as CSV
- Expose JSON API endpoints for ranking, tailoring, and database status

## Tech Stack

- Python
- Flask
- scikit-learn
- spaCy
- pandas
- pdfplumber
- python-docx
- SQLite
- python-dotenv

## Screens and Workflow

- `Home page`
  Introduces the ranking and tailoring tools in one interface.
- `Ranking workspace`
  Accepts job descriptions and resume uploads, then returns ranked results plus chart-based visual analysis.
- `Tailoring workspace`
  Generates edited resume content based on the job description.
- `Download flow`
  Exports ranking results as a CSV report.

The ranking view now includes:

- a bar chart for score comparison
- a doughnut chart for top-resume keyword coverage
- a line chart for missing-keyword pressure across resumes

## Screenshots

Home page and primary workflow:

![Home Page](output_screenshoot/Screenshot%202026-03-30%20224544.png)

Ranking results with shortlist table:

![Ranking Results](output_screenshoot/Screenshot%202026-03-30%20224556.png)

Resume tailoring workspace:

![Tailoring Workspace](output_screenshoot/Screenshot%202026-03-30%20224613.png)

Post-ranking visual analytics:

![Ranking Charts](output_screenshoot/Screenshot%202026-03-30%20224637.png)

## Project Structure

```text
AI_powerd_resume_ranker/
|-- app.py
|-- config.py
|-- requirements.txt
|-- .env
|-- Procfile
|-- runtime.txt
|-- modules/
|   |-- database.py
|   |-- extractor.py
|   |-- preprocessor.py
|   |-- ranker.py
|   |-- scorer.py
|   |-- tailor.py
|-- static/
|   |-- css/
|   |-- js/
|-- templates/
|-- tests/
```

## Local Setup

### 1. Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure environment variables

Update [.env](C:\Users\Rahul\OneDrive\Desktop\AI_powerd_resume_ranker\.env):

```env
SECRET_KEY=resume-ranker-dev-key
DATABASE_PATH=resume_ranker.db

# Set either AI_API_HOST or AI_API_URL
AI_API_HOST=
AI_API_URL=
AI_API_KEY=
AI_MODEL=gpt-4o-mini
```

Configuration notes:

- `AI_API_HOST` is for a base host like `https://api.example.com`
- `AI_API_URL` is for a full endpoint like `https://api.example.com/v1/chat/completions`
- resume ranking works locally and does not require an external API
- AI tailoring uses the configured API when available
- if no API is configured, AI tailoring falls back to the built-in local draft generator

### 4. Run the app

```powershell
python app.py
```

Then open:

- Local: `http://127.0.0.1:5000`
- Live: [https://make-resume-jd.onrender.com](https://make-resume-jd.onrender.com)

## API Endpoints

### `POST /api/rank`

Uploads resumes and returns ranked JSON results.

### `POST /api/tailor`

Generates a tailored resume draft from pasted resume text and a job description.

### `GET /api/db-status`

Returns database path and saved session counts.

### `GET /download`

Downloads the latest ranking report as CSV.

## Database

This project uses SQLite as a free backend database.

Stored data includes:

- ranking sessions
- tailored resume sessions

Default file:

- `resume_ranker.db`

To override the path:

```powershell
$env:DATABASE_PATH="resume_ranker.db"
python app.py
```

## Testing

Run:

```powershell
python -m pytest -q
```

Current local status:

- `8 passed`

## Deployment

This repository includes:

- `Procfile`
- `runtime.txt`

It is suitable for deployment on Render and similar Python hosting platforms.

Production URL:

[https://make-resume-jd.onrender.com](https://make-resume-jd.onrender.com)

## Future Improvements

- add authentication for recruiter dashboards
- store uploaded file metadata and session history in a richer admin view
- support OCR for scanned PDF resumes
- add screenshot assets for the GitHub README
- connect to a managed cloud database such as Supabase or Neon

## License

This project is currently best treated as educational or portfolio work unless a formal license is added.
