# Attendance Shortfall Alert System

A Streamlit dashboard for identifying students below the 75% attendance threshold, calculating the number of future classes they must attend to reach it, and summarizing attendance risk by section. Attendance calculations are performed in Python; Groq is used only for optional qualitative message wording.

## Project structure

```text
attendance-shortfall-alert/
├── app.py
├── attendance_logic.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── attendance.csv
├── data/
│   └── attendance.csv
├── prompts/
│   ├── student_alert.txt
│   ├── parent_alert.txt
│   └── hod_summary.txt
├── tests/
│   └── test_attendance.py
└── test-log.md
```

The root CSV and `data/attendance.csv` contain the same 100 synthetic records. Each row represents one student-subject record. If a student appears in multiple rows, the dashboard counts them once in the student metric; attendance and risk calculations apply to each record.

## Attendance calculation

The percentage is `classes_attended / classes_held * 100`; zero classes held is explicitly displayed as `0.00%`. The minimum future classes to attend, where each future attended class also increases classes held, is:

```text
ceil((0.75 * classes_held - classes_attended) / 0.25), not less than zero
```

A record below 75% is recoverable when that result is no greater than `remaining_classes`. Exactly 75% meets the requirement and is not classified as low attendance. Input values must be non-negative whole numbers, attended cannot exceed held, and required fields cannot be blank.

## Install and run in VS Code

1. Open the `attendance-shortfall-alert` folder in VS Code.
2. Install Python 3.10 or later if it is not already available.
3. Open **Terminal → New Terminal** and create a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` in place of `python` in the following commands.
4. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```
5. Start the dashboard:

   ```powershell
   streamlit run app.py
   ```

   The included sample data loads by default. You can also upload a CSV with the required columns.

## Groq API key (optional)

The dashboard works without Groq. AI wording requires an API key:

1. Create an account at [GroqCloud](https://console.groq.com/) and create an API key from the API Keys section.
2. For local use, copy `.env.example` to `.env`, replace the example value with your key, and restart Streamlit. `.env` is ignored by Git.
3. For Streamlit Community Cloud, deploy the repository, open the app's **Settings → Secrets**, and add:

   ```toml
   GROQ_API_KEY = "your_actual_key"
   ```

The key is never embedded in source code. Groq requests do not include uploaded CSVs, student IDs, names, or contact details. Per-student requests contain only an attendance status category; the verified figures are appended deterministically by Python. The HOD request contains only section-level aggregates. The model is instructed to provide non-numeric wording only, while exact figures remain outside the model-generated text.

## CSV format

Required headers:

```csv
student_id,section,subject,classes_held,classes_attended,remaining_classes
```

`student_id` is used by the dashboard to select/filter records and is not sent to Groq. The validator reports empty data, missing columns, invalid numeric values, negative counts, blank fields, and attended counts greater than held counts.

## Test

Run the hand-calculated formula and input validation tests from the project directory:

```powershell
python -m unittest discover -s tests -v
```

There are more than ten test cases, covering the 75% boundary, rounded class counts, recovery limits, zero classes held, empty data, missing columns, and inconsistent counts. See [test-log.md](./test-log.md) for the recorded test run.

## Deploy to Streamlit Community Cloud

1. Push this project to a GitHub repository. Do not commit `.env` or Streamlit secrets.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), choose **Create app**, select the repository and branch, and set the main file path to `app.py` (or `attendance-shortfall-alert/app.py` if deploying from a parent repository).
3. In the app settings, configure `GROQ_API_KEY` under **Secrets** using the TOML snippet above.
4. Deploy. `requirements.txt` installs the runtime dependencies. The sample file is included in the repository and loads automatically.

## Privacy note

Use synthetic or institution-approved data and follow your college's student-data policies. The app keeps the full CSV in the application process for calculations and display. Only anonymized attendance status wording or section aggregates are sent to Groq; for stricter environments, leave the API key unset and use the local dashboard/report without AI.
