from __future__ import annotations

import os
import re
from pathlib import Path

import pandas as pd
import streamlit as st
from groq import Groq
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

from attendance_logic import (
    ATTENDANCE_THRESHOLD,
    REQUIRED_COLUMNS,
    calculate_attendance,
    section_summary,
    validate_attendance,
)

ROOT = Path(__file__).resolve().parent
PROMPT_DIR = ROOT / "prompts"
load_dotenv(ROOT / ".env")

st.set_page_config(
    page_title="Attendance Shortfall Alert System",
    page_icon="📘",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background: #f4f8fc; }
    [data-testid="stHeader"] { background: rgba(244, 248, 252, 0.9); }
    .hero {
        padding: 1.5rem 1.8rem; border-radius: 16px;
        background: linear-gradient(115deg, #123f75, #2176b8);
        color: white; margin-bottom: 1.2rem;
    }
    .hero h1 { margin: 0 0 .45rem; font-size: 2rem; }
    .hero p { margin: 0; color: #e7f2ff; }
    div[data-testid="stMetric"] {
        background: white; border: 1px solid #e1eaf3;
        padding: 1rem; border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>Attendance Shortfall Alert System</h1>
      <p>Find attendance risks early, plan a path to 75%, and prepare clear, supportive alerts.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def get_api_key() -> str:
    key = os.getenv("GROQ_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("GROQ_API_KEY", "")).strip()
    except StreamlitSecretNotFoundError:
        return ""


def read_prompt(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def generate_ai_copy(prompt_name: str, context: str) -> str:
    """Use Groq only for non-numeric wording; Python-provided facts remain authoritative."""
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "Groq is not configured. Add GROQ_API_KEY to your environment or Streamlit secrets."
        )
    system_prompt = read_prompt(prompt_name)
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    "Write a concise supportive explanation using the context below. "
                    "Do not include any numbers, percentages, student names, IDs, or "
                    "invented facts. The application will append verified facts separately.\n\n"
                    + context
                ),
            },
        ],
        temperature=0.3,
        max_tokens=220,
    )
    copy = response.choices[0].message.content
    if not copy:
        raise RuntimeError("Groq returned an empty message.")
    copy = copy.strip()
    if re.search(r"\d", copy):
        raise RuntimeError("Groq returned numeric claims; no unverified figures were displayed.")
    return copy


st.subheader("1. Upload attendance data")
left, right = st.columns([3, 2])
with left:
    uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"])
with right:
    st.caption(
        "Required columns: " + ", ".join(REQUIRED_COLUMNS)
    )
    if st.button("Load included sample data", width="stretch"):
        st.session_state["use_sample"] = True

data: pd.DataFrame | None = None
if uploaded_file is not None:
    try:
        data = pd.read_csv(uploaded_file)
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as error:
        st.error(f"Could not read the uploaded CSV: {error}")
elif st.session_state.get("use_sample", True):
    try:
        data = pd.read_csv(ROOT / "data" / "attendance.csv")
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        st.error(f"Could not read the included sample file: {error}")

if data is not None:
    issues = validate_attendance(data)
    if issues:
        for issue in issues:
            st.error(issue)
    else:
        calculated = calculate_attendance(data)
        st.caption(f"Loaded {len(data):,} records.")

        st.subheader("2. At-a-glance")
        low = calculated[calculated["low_attendance"]]
        recoverable_count = int((low["status"] == "Recoverable").sum())
        non_recoverable_count = int((low["status"] == "Non-recoverable").sum())
        metrics = st.columns(4)
        metrics[0].metric("Students", calculated["student_id"].nunique())
        metrics[1].metric("Below 75%", len(low))
        metrics[2].metric("Recoverable", recoverable_count)
        metrics[3].metric("Non-recoverable", non_recoverable_count)

        st.subheader("3. Attendance overview")
        chart_col, section_col = st.columns(2)
        with chart_col:
            st.markdown("**Student attendance percentages**")
            chart_data = calculated.set_index("student_id")[
                ["attendance_percentage"]
            ].rename(columns={"attendance_percentage": "Attendance %"})
            st.bar_chart(chart_data, color="#2476b9")
        with section_col:
            st.markdown("**Weighted attendance by section**")
            summary = section_summary(data)
            section_chart = summary.set_index("section")[
                ["average_attendance_percentage"]
            ].rename(columns={"average_attendance_percentage": "Attendance %"})
            st.bar_chart(section_chart, color="#45a0d4")
            st.dataframe(
                summary.rename(
                    columns={
                        "average_attendance_percentage": "Average attendance %",
                        "low_attendance": "Below 75%",
                        "non_recoverable": "Non-recoverable",
                    }
                ).style.format({"Average attendance %": "{:.2f}%"}),
                width="stretch",
                hide_index=True,
            )

        st.subheader("4. Find and review students")
        filters = st.columns([2, 1, 1])
        query = filters[0].text_input("Search student ID")
        sections = ["All sections"] + sorted(calculated["section"].astype(str).unique())
        selected_section = filters[1].selectbox("Section", sections)
        status_options = ["All statuses"] + sorted(calculated["status"].unique())
        selected_status = filters[2].selectbox("Attendance status", status_options)
        visible = calculated.copy()
        if query.strip():
            visible = visible[
                visible["student_id"].astype(str).str.contains(query.strip(), case=False)
            ]
        if selected_section != "All sections":
            visible = visible[visible["section"].astype(str) == selected_section]
        if selected_status != "All statuses":
            visible = visible[visible["status"] == selected_status]

        display_columns = [
            "student_id",
            "section",
            "subject",
            "classes_held",
            "classes_attended",
            "remaining_classes",
            "attendance_percentage",
            "classes_needed",
            "status",
        ]
        st.dataframe(
            visible[display_columns].rename(
                columns={
                    "attendance_percentage": "Attendance %",
                    "classes_needed": "Classes needed",
                }
            ).style.format({"Attendance %": "{:.2f}%"}),
            width="stretch",
            hide_index=True,
        )
        st.download_button(
            "Download calculated attendance report",
            data=calculated.to_csv(index=False).encode("utf-8"),
            file_name="attendance_report.csv",
            mime="text/csv",
        )

        st.subheader("5. AI-assisted messages")
        st.caption(
            "Groq receives only attendance figures or section aggregates—never student IDs, "
            "names, contact details, or the uploaded CSV. Verified figures are generated in Python."
        )
        if not get_api_key():
            st.info(
                "Add a Groq API key to enable AI wording. The facts and downloadable report "
                "work without an API key."
            )

        tab_student, tab_parent, tab_hod = st.tabs(
            ["Student alert", "Parent alert", "HOD summary"]
        )
        at_risk = low.sort_values(["section", "student_id"])
        if at_risk.empty:
            with tab_student:
                st.success("There are no students below the attendance requirement.")
            with tab_parent:
                st.success("There are no attendance-shortfall parent messages to prepare.")
        else:
            with tab_student:
                selected_id = st.selectbox(
                    "Choose a student record",
                    at_risk["student_id"].astype(str).tolist(),
                    key="student_alert_id",
                )
                row = at_risk[at_risk["student_id"].astype(str) == selected_id].iloc[0]
                student_facts = (
                    f"Current attendance: {row['attendance_percentage']:.2f}%. "
                    f"Classes needed to reach 75%: {int(row['classes_needed'])}. "
                    f"Remaining classes: {int(row['remaining_classes'])}. "
                    f"Recovery status: {row['status']}."
                )
                if st.button("Generate student alert", key="generate_student"):
                    try:
                        wording = generate_ai_copy(
                            "student_alert.txt",
                            f"Current attendance is below {ATTENDANCE_THRESHOLD}%. "
                            f"The recovery status is {row['status'].lower()}.",
                        )
                        st.session_state["student_copy"] = wording
                    except Exception as error:
                        st.error(f"Could not generate the student alert: {error}")
                if st.session_state.get("student_copy"):
                    st.info(f"{st.session_state['student_copy']}\n\n{student_facts}")
            with tab_parent:
                parent_id = st.selectbox(
                    "Choose a student record",
                    at_risk["student_id"].astype(str).tolist(),
                    key="parent_alert_id",
                )
                row = at_risk[at_risk["student_id"].astype(str) == parent_id].iloc[0]
                parent_facts = (
                    f"Attendance: {row['attendance_percentage']:.2f}% (minimum required: "
                    f"{ATTENDANCE_THRESHOLD:.0f}%). Classes needed: {int(row['classes_needed'])}. "
                    f"Remaining classes: {int(row['remaining_classes'])}. "
                    f"Recovery status: {row['status']}."
                )
                if st.button("Generate parent alert", key="generate_parent"):
                    try:
                        wording = generate_ai_copy(
                            "parent_alert.txt",
                            f"Attendance is below the required {ATTENDANCE_THRESHOLD}%. "
                            f"Recovery status is {row['status'].lower()}.",
                        )
                        st.session_state["parent_copy"] = wording
                    except Exception as error:
                        st.error(f"Could not generate the parent alert: {error}")
                if st.session_state.get("parent_copy"):
                    st.info(f"{st.session_state['parent_copy']}\n\n{parent_facts}")

        with tab_hod:
            facts = section_summary(data)
            st.dataframe(facts,             width="stretch", hide_index=True)
            if st.button("Generate HOD observations", key="generate_hod"):
                context = facts[
                    ["section", "students", "average_attendance_percentage", "low_attendance", "non_recoverable"]
                ].to_string(index=False)
                try:
                    wording = generate_ai_copy(
                        "hod_summary.txt",
                        "Section aggregates are provided separately by the application. "
                        "Give qualitative observations only; do not state numbers.\n" + context,
                    )
                    st.session_state["hod_copy"] = wording
                except Exception as error:
                    st.error(f"Could not generate the HOD summary: {error}")
            if st.session_state.get("hod_copy"):
                st.info(st.session_state["hod_copy"])
                st.write(facts.to_string(index=False))
else:
    st.info("Upload a CSV or load the included sample data to get started.")

st.divider()
st.caption("Attendance is calculated from the uploaded records. A zero-held record is shown as 0.00%.")
