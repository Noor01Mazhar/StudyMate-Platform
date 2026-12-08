import os
import requests
import json
import sqlite3
import base64
from PIL import Image
import pytesseract

from pptx import Presentation

from datetime import date, datetime, timedelta
from pathlib import Path
from html import escape
import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

# Load environment variables and configure Streamlit before any UI is rendered.
load_dotenv(override=True)

st.set_page_config(
    page_title="StudyMate AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "data" / "studymate.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


# Configure Tesseract OCR
_TESSERACT_CANDIDATES = [
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
]

_TESSERACT_EXE = next(
    (p for p in _TESSERACT_CANDIDATES if p.is_file()),
    None
)

if _TESSERACT_EXE is not None:
    pytesseract.pytesseract.tesseract_cmd = str(_TESSERACT_EXE)

    _TESSDATA_DIR = _TESSERACT_EXE.parent / "tessdata"

    if _TESSDATA_DIR.is_dir():
        os.environ["TESSDATA_PREFIX"] = str(_TESSDATA_DIR)
else:
    print("WARNING: Tesseract OCR was not found.")


def ask_ai(prompt, system_prompt=None):
    """Try Gemini first, then OpenRouter as fallback."""

    system = system_prompt or (
        "You are StudyMate AI, a patient and accurate learning tutor. "
        "Explain clearly and never invent document citations."
    )

    errors = []

    if not isinstance(prompt, str) or not prompt.strip():
        st.session_state["last_ai_error"] = "Please enter a valid prompt."
        return None

    # Provider 1: Gemini
    if gemini_client is not None:
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=f"{system}\n\n{prompt}",
            )

            answer = getattr(response, "text", None)

            if isinstance(answer, str) and answer.strip():
                st.session_state["last_ai_provider"] = "Gemini"
                st.session_state["last_ai_error"] = ""
                return answer.strip()

            errors.append("Gemini returned an empty response.")

        except Exception as error:
            errors.append(f"Gemini error: {error}")
            print(f"Gemini failed: {error}")

    else:
        errors.append("Gemini client is not initialized.")

    # Provider 2: OpenRouter fallback
    if OPENROUTER_API_KEY:
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost:8501",
                    "X-Title": "StudyMate AI",
                },
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                },
                timeout=45,
            )

            response.raise_for_status()
            data = response.json()

            answer = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )

            if isinstance(answer, list):
                answer = "".join(
                    part.get("text", "")
                    for part in answer
                    if isinstance(part, dict)
                )

            if isinstance(answer, str) and answer.strip():
                st.session_state["last_ai_provider"] = "OpenRouter"
                st.session_state["last_ai_error"] = ""
                return answer.strip()

            errors.append("OpenRouter returned an empty response.")

        except Exception as error:
            errors.append(f"OpenRouter error: {error}")
            print(f"OpenRouter failed: {error}")

    else:
        errors.append("OpenRouter API key is missing.")

    # Both providers failed
    error_message = " | ".join(errors)

    st.session_state["last_ai_provider"] = "Unavailable"
    st.session_state["last_ai_error"] = error_message

    print("AI errors:", error_message)

    return None



# ============================================================
# ==========================================================
# DESIGN SYSTEM - ONE CONSISTENT, HIGH-CONTRAST THEME
# ==========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

/* =========================================
   STUDYMATE AI — GLOBAL PURPLE NAVY THEME
   ========================================= */

:root {
    --ink: #edf4ff;
    --muted: #bdcce0;
    --panel: #12223b;
    --line: #344968;
    --cyan: #54e2e8;
    --violet: #9b8cff;

    /* SAME THEME AS NAVIGATION BAR */
    --app-bg-1: #17152E;
    --app-bg-2: #11182D;
    --app-bg-3: #101426;
}

/* Main application background */
html,
body,
[data-testid="stApp"],
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background:
        radial-gradient(
            circle at 15% 5%,
            rgba(139, 92, 246, 0.22),
            transparent 35%
        ),
        linear-gradient(
            160deg,
            #17152E,
            #11182D,
            #101426
        ) !important;

    color: var(--ink) !important;
    font-family: 'DM Sans', sans-serif !important;
}

/* Keep main content transparent to show global background */
[data-testid="stMain"] > div,
[data-testid="stMainBlockContainer"] {
    background: transparent !important;
}

/* Direction */
html,
body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stAppViewBlockContainer"] {
    direction: ltr !important;
}

.urdu-text,
.arabic-text {
    direction: rtl;
    text-align: right;
}

/* Header */
[data-testid="stHeader"] {
    background: transparent !important;
}

/* Main content spacing */
.block-container {
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* =========================================
   TYPOGRAPHY
   ========================================= */

.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp h5 {
    color: #ffffff !important;
    font-family: 'Space Grotesk', sans-serif !important;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
.stApp .stMarkdown {
    color: #edf4ff !important;
}

.stApp label,
[data-testid="stCaptionContainer"] p,
.stCaption {
    color: #c5d5eb !important;
}

/* =========================================
   SIDEBAR — ORIGINAL PURPLE NAVY COLOUR
   ========================================= */

[data-testid="stSidebar"] {
    background:
        radial-gradient(
            circle at 15% 5%,
            rgba(139, 92, 246, 0.22),
            transparent 35%
        ),
        linear-gradient(
            160deg,
            #17152E,
            #11182D,
            #101426
        ) !important;

    border-right: 1px solid rgba(167, 139, 250, 0.25) !important;
}

[data-testid="stSidebar"] > div {
    background: transparent !important;
}

[data-testid="stSidebar"] h2 {
    color: #FFFFFF !important;
    font-size: 25px !important;
    font-weight: 800 !important;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    color: #E5E7EB !important;
}

/* Navigation container */
[data-testid="stSidebar"] [data-testid="stRadio"] {
    background: rgba(255,255,255,0.025);
    padding: 12px;
    border-radius: 16px;
}

/* Navigation items */
[data-testid="stSidebar"] [data-testid="stRadio"] label {
    min-height: 48px !important;
    padding: 12px 14px !important;
    margin-bottom: 7px !important;
    border-radius: 12px !important;
    background: rgba(255,255,255,0.045);
    border: 1px solid transparent;
    transition: all 0.2s ease;
}

/* Navigation hover */
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(139,92,246,0.18) !important;
    border-color: rgba(167,139,250,0.4);
    transform: translateX(3px);
}

/* Selected navigation item */
[data-testid="stSidebar"] [data-testid="stRadio"]
label:has(input:checked) {
    background: linear-gradient(
        100deg,
        #7138D9,
        #4935A8
    ) !important;

    border: 1px solid #A78BFA !important;
    box-shadow: 0 0 15px rgba(139,92,246,0.3);
}

/* Hide radio circles */
[data-testid="stSidebar"] [data-testid="stRadio"]
label > div:first-child {
    display: none !important;
}

[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.12) !important;
}

/* =========================================
   METRIC CARDS
   ========================================= */

[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        #162a48,
        #0d1b31
    ) !important;

    border: 1px solid var(--line) !important;
    border-radius: 16px !important;
    padding: 17px !important;
}

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] *,
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    opacity: 1 !important;
}

[data-testid="stMetricDelta"],
[data-testid="stMetricDelta"] *,
[data-testid="stMetricDelta"] span,
[data-testid="stMetricDelta"] svg {
    background: transparent !important;
    color: #8ce9c1 !important;
    fill: #8ce9c1 !important;
    -webkit-text-fill-color: #8ce9c1 !important;
    opacity: 1 !important;
}

/* =========================================
   TEXT INPUTS
   ========================================= */

.stTextInput input,
.stTextArea textarea,
.stDateInput input,
.stNumberInput input {
    background: #14243d !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    border: 1px solid #526987 !important;
    border-radius: 10px !important;
    caret-color: var(--cyan) !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #b8c9df !important;
    -webkit-text-fill-color: #b8c9df !important;
    opacity: 1 !important;
}

/* =========================================
   CHAT INPUT
   ========================================= */

[data-testid="stChatInput"] {
    background: #101f36 !important;
    border: 1px solid #526987 !important;
    border-radius: 16px !important;
    padding: 8px !important;
}

[data-testid="stChatInput"] > div {
    background: #101f36 !important;
    border: none !important;
}

[data-testid="stChatInput"] textarea {
    background: #101f36 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    caret-color: #54e2e8 !important;
    font-size: 16px !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #b8c9df !important;
    -webkit-text-fill-color: #b8c9df !important;
    opacity: 1 !important;
}

[data-testid="stChatInput"]:focus-within {
    border: 2px solid #54e2e8 !important;
    box-shadow: 0 0 12px rgba(84,226,232,0.18) !important;
}

[data-testid="stChatInput"] button {
    color: #ffffff !important;
}

/* =========================================
   SELECT BOXES
   ========================================= */

.stSelectbox [data-baseweb="select"] > div,
.stMultiSelect [data-baseweb="select"] > div {
    background: #14243d !important;
    border-color: #526987 !important;
}

.stSelectbox [data-baseweb="select"] *,
.stMultiSelect [data-baseweb="select"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* Dropdown menus */
[data-baseweb="popover"],
[data-baseweb="menu"],
[data-baseweb="listbox"] {
    background: #ffffff !important;
}

[data-baseweb="menu"] *,
[data-baseweb="listbox"] * {
    color: #172b45 !important;
    -webkit-text-fill-color: #172b45 !important;
}

/* =========================================
   BUTTONS
   ========================================= */

.stButton button,
.stDownloadButton button,
.stFormSubmitButton button {
    background: linear-gradient(
        100deg,
        #087fad,
        #5146a6
    ) !important;

    color: #ffffff !important;
    border: 1px solid #54e2e8 !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    min-height: 42px;
}

.stButton button *,
.stDownloadButton button *,
.stFormSubmitButton button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* =========================================
   FILE UPLOADER
   ========================================= */

[data-testid="stFileUploader"] {
    background: transparent !important;
}

[data-testid="stFileUploader"] section {
    background: #f8fafc !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 12px !important;
    padding: 14px !important;
}

[data-testid="stFileUploader"] section,
[data-testid="stFileUploader"] section small,
[data-testid="stFileUploader"] section span,
[data-testid="stFileUploader"] section p,
[data-testid="stFileUploader"] section div {
    color: #26364a !important;
    -webkit-text-fill-color: #26364a !important;
}


[data-testid="stFileUploader"] section button {
    background: linear-gradient(
        100deg,
        #7138D9,
        #4935A8
    ) !important;

    border: 1px solid #A78BFA !important;
    border-radius: 9px !important;
    min-height: 40px !important;
    color: #ffffff !important;
}

[data-testid="stFileUploader"] section button:hover {
    background: linear-gradient(
        100deg,
        #8250E8,
        #5B45BE
    ) !important;
    border-color: #C4B5FD !important;
}

[data-testid="stFileUploader"] section button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}


[data-testid="stFileUploader"] section button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* =========================================
   ALERTS
   ========================================= */

div[data-testid="stAlert"],
div[data-testid="stAlert"] > div {
    background: #14243d !important;
    background-color: #14243d !important;
    border: 1px solid #496080 !important;
    border-radius: 12px !important;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] div,
div[data-testid="stAlert"] li {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

div[data-testid="stAlert"] svg {
    color: #54e2e8 !important;
    fill: currentColor !important;
}

/* =========================================
   EXPANDERS AND CHAT MESSAGES
   ========================================= */

[data-testid="stExpander"] {
    background: #101f38 !important;
    border: 1px solid #496080 !important;
    border-radius: 12px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] details {
    background: #101f38 !important;
    border-radius: 10px !important;
}

[data-testid="stExpander"] details {
    border: 1px solid #496080 !important;
}

[data-testid="stChatMessage"] {
    background: #11223b !important;
    border: 1px solid #344968 !important;
    border-radius: 14px !important;
}

/* =========================================
   RADIO AND CHECKBOX
   ========================================= */

.stRadio label,
.stCheckbox label {
    color: #edf4ff !important;
}

/* =========================================
   APP-SPECIFIC COMPONENTS
   ========================================= */

.hero {
    padding: 28px 30px;
    border: 1px solid rgba(84,226,232,.25);
    border-radius: 22px;

    background:
        radial-gradient(
            circle at 90% 15%,
            rgba(84,226,232,.16),
            transparent 28%
        ),
        linear-gradient(
            115deg,
            #122746,
            #171d42 65%,
            #25204d
        );

    margin-bottom: 22px;
    box-shadow: 0 18px 50px rgba(0,0,0,.18);
}

.hero h1 {
    margin: 8px 0;
}

.hero p {
    color: #d0def3 !important;
    margin: 0;
}

.eyebrow {
    color: #75e8eb !important;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: .16em;
    text-transform: uppercase;
}

.panel {
    background: linear-gradient(
        145deg,
        #11213a,
        #0c192d
    );

    border: 1px solid var(--line);
    border-radius: 17px;
    padding: 18px 20px;
}

.small-muted {
    color: #bdcce0 !important;
    font-size: 13px;
}

.pill {
    display: inline-block;
    padding: 5px 10px;
    border: 1px solid rgba(84,226,232,.3);
    border-radius: 99px;
    color: #75e8eb !important;
    font-size: 11px;
    letter-spacing: .08em;
}

/* =========================================
   PROGRESS BARS
   ========================================= */

div[data-testid="stProgressBar"] > div {
    background: rgba(255,255,255,0.12);
    border-radius: 20px;
}

div[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(
        90deg,
        #54e2e8,
        #9b8cff
    ) !important;
    border-radius: 20px !important;
}

[data-testid="stSidebar"] [data-testid="stProgressBar"] > div {
    background: rgba(255,255,255,0.12);
    border-radius: 20px;
}

[data-testid="stSidebar"] [data-testid="stProgressBar"] > div > div {
    background: linear-gradient(
        90deg,
        #8B5CF6,
        #3B82F6
    ) !important;
    border-radius: 20px !important;
}

/* =========================================
   PDF TEXT AND DOCUMENT PREVIEWS
   ========================================= */

[data-testid="stText"],
[data-testid="stText"] pre,
.stApp pre,
.stApp code,
.stApp pre *,
.stApp code * {
    color: #edf4ff !important;
    -webkit-text-fill-color: #edf4ff !important;
    background-color: #14243d !important;
    opacity: 1 !important;
}

[data-testid="stExpander"] [data-testid="stText"] {
    background: #14243d !important;
    border-radius: 8px !important;
    padding: 12px !important;
}

.pdf-text-scroll {
    direction: rtl;
    height: 450px;
    overflow-y: auto;
    overflow-x: auto;
    background: #14243d;
    border: 1px solid #344968;
    border-radius: 10px;
    padding: 15px;
}

.pdf-text-content {
    direction: ltr;
    text-align: left;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: #edf4ff;
    font-family: monospace;
    font-size: 14px;
    line-height: 1.5;
}

/* =========================================
   DELETE DOCUMENT BUTTON
   ========================================= */

div[data-testid="stButton"] button[kind="secondary"] {
    color: #ff3333 !important;
    -webkit-text-fill-color: #ff3333 !important;
    font-size: 26px !important;
    font-weight: 900 !important;
    background-color: #ffffff !important;
    border: 1px solid #ff3333 !important;
}

div[data-testid="stButton"] button[kind="secondary"] p {
    color: #ff3333 !important;
    -webkit-text-fill-color: #ff3333 !important;
}

/* =========================================
   TOOLTIP
   ========================================= */

[role="tooltip"],
[role="tooltip"] *,
div[data-testid="stTooltip"],
div[data-testid="stTooltip"] *,
div[data-testid="stTooltipContent"],
div[data-testid="stTooltipContent"] * {
    background-color: #14243d !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    opacity: 1 !important;
    font-weight: 700 !important;
}

/* Tooltip selection */
div[data-testid="stTooltipContent"] ::selection,
div[data-testid="stTooltip"] ::selection {
    background: #000000 !important;
    color: #ffffff !important;
}

/* Delete document text */
div[data-testid="stButton"]:has(button[aria-label="Delete this document"]) button,
div[data-testid="stButton"]:has(button[title="Delete this document"]) button,
div[data-testid="stButton"]:has(button[aria-label="Delete this document"]) button *,
div[data-testid="stButton"]:has(button[title="Delete this document"]) button * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}

/* =========================================
   FINAL TOOLTIP CONTRAST
   ========================================= */

[data-baseweb="tooltip"],
[data-baseweb="tooltip"] *,
div[role="tooltip"],
div[role="tooltip"] * {
    background-color: #ffffff !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    opacity: 1 !important;
    font-weight: 700 !important;
}

/* =========================================
   DIVIDERS
   ========================================= */

hr {
    border-color: var(--line) !important;
}

.learning-title {
    font-size: 38px !important;
    font-weight: 800 !important;
    line-height: 1.3 !important;
    margin-bottom: 18px !important;
}

div[role="radiogroup"] label p {
    font-size: 20px !important;
    font-weight: 600 !important;
}

div[role="radiogroup"] label {
    padding: 8px 12px !important;
}
</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# DATABASE
# ============================================================

def conn():
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with conn() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks(
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                subject TEXT,
                due TEXT,
                priority TEXT,
                done INTEGER DEFAULT 0,
                created TEXT
            );

            CREATE TABLE IF NOT EXISTS quiz_results(
                id INTEGER PRIMARY KEY,
                topic TEXT,
                score INTEGER,
                total INTEGER,
                created TEXT
            );

            CREATE TABLE IF NOT EXISTS study_sessions(
                id INTEGER PRIMARY KEY,
                subject TEXT,
                minutes INTEGER,
                created TEXT
            );

            CREATE TABLE IF NOT EXISTS flashcards(
                id INTEGER PRIMARY KEY,
                question TEXT,
                answer TEXT,
                subject TEXT,
                created TEXT
            );

            CREATE TABLE IF NOT EXISTS documents(
                id INTEGER PRIMARY KEY,
                name TEXT,
                text TEXT,
                created TEXT
            );

            CREATE TABLE IF NOT EXISTS profile(
                id INTEGER PRIMARY KEY CHECK(id=1),
                name TEXT,
                goal INTEGER,
                focus TEXT
            );

            INSERT OR IGNORE INTO profile(id,name,goal,focus)
            VALUES(1,'Student',3,'Consistent learning');
            """
        )


init_db()


def query(sql, args=(), one=False):
    with conn() as connection:
        rows = connection.execute(sql, args).fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, args=()):
    with conn() as connection:
        cursor = connection.execute(sql, args)
        connection.commit()
        return cursor.lastrowid


# ============================================================
# OPENROUTER AI PROVIDER
# ============================================================

def get_api_key():
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("OPENROUTER_API_KEY", "")).strip()
    except Exception:
        return ""


def get_model():
    model = os.getenv("OPENROUTER_MODEL", "").strip()
    if model:
        return model
    try:
        secret_model = str(st.secrets.get("OPENROUTER_MODEL", "")).strip()
        if secret_model:
            return secret_model
    except Exception:
        pass
    # Set OPENROUTER_MODEL in .env to a model currently available to your account.
    return "openai/gpt-4o-mini"


# ============================================================
# STUDYMATE AI — CONFIGURATION
# ============================================================

def get_secret(name, default=""):
    """Read a key from .env first, then Streamlit secrets."""
    value = os.getenv(name, "").strip()
    if value:
        return value

    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


# Gemini configuration
GEMINI_API_KEY = get_secret("GEMINI_API_KEY")

GEMINI_MODEL = get_secret(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

gemini_client = None

if GEMINI_API_KEY:
    try:
        from google import genai
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as error:
        print(f"Gemini initialization failed: {error}")


# OpenRouter configuration
OPENROUTER_API_KEY = get_secret("OPENROUTER_API_KEY")
OPENROUTER_MODEL = get_secret(
    "OPENROUTER_MODEL",
    "openrouter/free"
)

# Optional: configure a different model for image analysis.
OPENROUTER_VISION_MODEL = get_secret("OPENROUTER_VISION_MODEL")


def save_pptx_document(upload):
    """Extract text from a PowerPoint presentation."""
    try:
        presentation = Presentation(upload)
        slide_text = []

        for number, slide in enumerate(presentation.slides, start=1):
            parts = []

            for shape in slide.shapes:
                if shape.has_text_frame and shape.text.strip():
                    parts.append(shape.text.strip())

                if shape.has_table:
                    for row in shape.table.rows:
                        parts.append(
                            " | ".join(cell.text for cell in row.cells)
                        )

            slide_text.append(
                f"[Slide {number}]\n" + "\n".join(parts)
            )

        text = "\n\n".join(slide_text)

        if not text.strip():
            st.error("No readable text was found in this presentation.")
            return

        st.session_state.document_text = text
        st.session_state.document_name = upload.name

        existing = query(
            "SELECT id FROM documents WHERE name=? ORDER BY id DESC LIMIT 1",
            (upload.name,),
            one=True,
        )

        if existing:
            execute(
                "UPDATE documents SET text=?, created=? WHERE id=?",
                (text, datetime.now().isoformat(timespec="minutes"), existing["id"]),
            )
        else:
            execute(
                "INSERT INTO documents(name,text,created) VALUES(?,?,?)",
                (upload.name, text, datetime.now().isoformat(timespec="minutes")),
            )

        st.success(f"Imported {upload.name} successfully.")

    except Exception as error:
        st.error(f"Could not read this PowerPoint: {error}")


def ask_ai_about_image(image_file, question):
    """Ask a vision-capable OpenRouter model to explain an image."""
    key = get_api_key()

    if not key:
        st.error("OpenRouter API key not found.")
        return None

    vision_model = os.getenv("OPENROUTER_VISION_MODEL", "").strip()

    if not vision_model:
        st.error("Please configure OPENROUTER_VISION_MODEL in your .env file.")
        return None

    try:
        from openai import OpenAI

        image_bytes = image_file.getvalue()
        mime_type = image_file.type or "image/jpeg"
        encoded_image = base64.b64encode(image_bytes).decode("utf-8")

        client = OpenAI(
            api_key=key,
            base_url="https://openrouter.ai/api/v1",
        )

        response = client.chat.completions.create(
            model=vision_model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "You are StudyMate AI, a patient study tutor. "
                                "Explain this study picture step by step in "
                                "simple language. Be accurate and mention "
                                "anything that is unclear.\n\n"
                                f"Student's question: {question or 'Please explain this image.'}"
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{encoded_image}"
                            },
                        },
                    ],
                }
            ],
            temperature=0.3,
        )

        return response.choices[0].message.content

    except Exception as error:
        st.error(f"Could not analyze the picture: {error}")
        return None
#docUMENT AND PROFILE HELPERS=================================
# ============================================================

def current_doc():
    return st.session_state.get("document_text", "")


def get_profile():
    return query("SELECT * FROM profile WHERE id=1", one=True)


profile = get_profile()
name = profile["name"] if profile else "Student"


def document_context(limit=18000):
    text = current_doc()
    return text[:limit] if text else ""



@st.cache_data(show_spinner=False)
def extract_pdf_text_cached(raw):
    """Extract PDF text and cache the result."""

    if fitz is None:
        raise RuntimeError(
            "PDF support requires PyMuPDF. Install using: pip install pymupdf"
        )

    extracted_pages = []

    with fitz.open(stream=raw, filetype="pdf") as pdf:

        page_count = len(pdf)

        for index, page in enumerate(pdf):

            # Extract normal PDF text first
            page_text = page.get_text("text").strip()

            # OCR only scanned pages
            if not page_text:

                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                page_text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                ).strip()

            extracted_pages.append(
                f"[Page {index + 1}]\n{page_text}"
            )

    return "\n\n".join(extracted_pages), page_count

def save_document(upload):
    """Extract and save text from PDF and image files."""

    try:
        extension = Path(upload.name).suffix.lower()

        text = ""
        page_count = 1

        # PDF FILE EXTRACTION
        if extension == ".pdf":

            if fitz is None:
                st.error(
                    "PDF support requires PyMuPDF. "
                    "Install using: pip install pymupdf"
                )
                return


            raw = upload.getvalue()
            text, page_count = extract_pdf_text_cached(raw)

        # IMAGE FILE EXTRACTION
        elif extension in [".png", ".jpg", ".jpeg", ".webp"]:

            text = extract_image_text(upload)

        else:
            st.error("Unsupported file format.")
            return

        # CHECK EXTRACTED TEXT
        if not text.strip():
            st.error(
                "No readable text found. "
                "Please upload a clearer document or image."
            )
            return

        # SAVE EXTRACTED TEXT
        st.session_state.document_text = text
        st.session_state.document_name = upload.name

        # CHECK EXISTING DOCUMENT
        existing = query(
            "SELECT id FROM documents "
            "WHERE name=? ORDER BY id DESC LIMIT 1",
            (upload.name,),
            one=True,
        )

        # UPDATE OR INSERT DOCUMENT
        if existing:
            execute(
                "UPDATE documents SET text=?,created=? WHERE id=?",
                (
                    text,
                    datetime.now().isoformat(timespec="minutes"),
                    existing["id"],
                ),
            )

        else:
            execute(
                "INSERT INTO documents(name,text,created) VALUES(?,?,?)",
                (
                    upload.name,
                    text,
                    datetime.now().isoformat(timespec="minutes"),
                ),
            )

        # SUCCESS MESSAGE
        st.success(
            f"Imported {upload.name} · "
            f"{page_count} page(s) · "
            f"{len(text):,} characters"
        )

    except Exception as error:
        st.error(f"Could not read this document: {error}")

def extract_image_text(upload):
    """Extract text from PNG, JPG and WEBP images using OCR."""
    try:
        upload.seek(0)

        image = Image.open(upload)
        image = image.convert("RGB")

        text = pytesseract.image_to_string(
            image,
            lang="eng"
        )

        return text.strip()

    except Exception as error:
        st.error(f"Image OCR failed: {error}")
        return ""

def load_saved_document(document_id):
    """Load a saved document into the shared workspace session."""
    row = query(
        "SELECT name, text FROM documents WHERE id=?",
        (document_id,),
        one=True,
    )
    if not row or not row["text"]:
        st.session_state["document_text"] = ""
        st.session_state["document_name"] = ""
        st.session_state["document_load_error"] = "The saved document is empty or could not be found."
        return

    st.session_state["document_text"] = row["text"]
    st.session_state["document_name"] = row["name"]
    st.session_state["document_id"] = document_id
    st.session_state["document_load_notice"] = (
    f"Loaded {row['name']} · {len(row['text']):,} characters"
    )
    # Clear document-specific generated content when switching documents.
    st.session_state.pop("summary", None)
    st.session_state.pop("pdf_chat", None)
    st.session_state.pop("quiz_questions", None)

def delete_saved_document(document_id):
    """Permanently delete a saved document from history."""

    execute(
        "DELETE FROM documents WHERE id=?",
        (document_id,),
    )

    # Clear the workspace if this is the currently loaded document.
    if st.session_state.get("document_id") == document_id:
        st.session_state["document_text"] = ""
        st.session_state["document_name"] = ""
        st.session_state["document_id"] = None

    st.success("Document deleted successfully.")


def title_block(kicker, title, subtitle):
    st.markdown(
        f"""
        <div class="hero">
            <div class="eyebrow">{escape(str(kicker))}</div>
            <h1>{escape(str(title))}</h1>
            <p>{escape(str(subtitle))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def chart_theme(fig, height=300):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce8fa",
        margin=dict(l=8, r=8, t=22, b=8),
        xaxis=dict(showgrid=False, zeroline=False),
        yaxis=dict(
            gridcolor="rgba(145,177,226,.16)",
            zeroline=False,
        ),
    )
    return fig


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

PAGE_OPTIONS = [
    "◈  Overview",
    "✦  Learning",
    "⌘  AI Study Hub",
    "◎  Chat with PDF",
    "◉  AI Tutor",
    "▱  Study Planner",
    "⚙  Profile",
]

LEARNING_OPTIONS = [
    "▤  PDF Library",
    "✧  AI Summary",
    "⚡  Quiz Studio",
    "▧  Flashcards",
    "⌁  Learning Analytics",
]

if "active_page" not in st.session_state:
    st.session_state.active_page = PAGE_OPTIONS[0]

# Support Overview quick actions, including tools nested under Learning.
quick_page = st.session_state.pop("quick_page", None)
if quick_page in PAGE_OPTIONS:
    st.session_state.active_page = quick_page
elif quick_page in LEARNING_OPTIONS:
    st.session_state.active_page = "✦  Learning"
    st.session_state.learning_tool = quick_page

if st.session_state.get("learning_tool") not in LEARNING_OPTIONS:
    st.session_state.learning_tool = LEARNING_OPTIONS[0]

with st.sidebar:
    st.markdown("## ✦ StudyMate **AI**")
    st.markdown(
        '<span class="pill">PERSONAL LEARNING SYSTEM</span>',
        unsafe_allow_html=True,
    )
    st.write("")

    page = st.radio(
        "WORKSPACE",
        PAGE_OPTIONS,
        key="active_page",
        label_visibility="visible",
    )

    st.divider()
    st.markdown("**YOUR LEARNING STATUS**")

    total_tasks = query("SELECT COUNT(*) n FROM tasks", one=True)["n"]
    completed_tasks = query(
        "SELECT COUNT(*) n FROM tasks WHERE done=1", one=True
    )["n"]

    st.progress(completed_tasks / total_tasks if total_tasks else 0)
    st.caption(f"{completed_tasks} of {total_tasks} tasks completed")
    st.caption("StudyMate AI · Build your momentum")

# Show the Learning submenu only when Learning is selected.

# Show the Learning submenu only when Learning is selected.
if page.startswith("✦"):
    st.markdown(
        "<div class='learning-title'>✦ Learning</div>",
        unsafe_allow_html=True
    )

    learning_choice = st.radio(
        "LEARNING TOOLS",
        LEARNING_OPTIONS,
        key="learning_tool",
        horizontal=True,
        label_visibility="collapsed",
    )

    page = learning_choice

#============================================================
# PAGE: OVERVIEW
# ============================================================

if page.startswith("◈"):
    title_block(
        "YOUR AI LEARNING COMMAND CENTER",
        f"Welcome back, {name} ✦",
        "A clearer path to your next breakthrough starts here.",
    )

    quiz_count = query("SELECT COUNT(*) n FROM quiz_results", one=True)["n"]
    average_score = query(
        "SELECT AVG(100.0*score/NULLIF(total,0)) a FROM quiz_results",
        one=True,
    )["a"] or 0
    total_minutes = query(
        "SELECT COALESCE(SUM(minutes),0) n FROM study_sessions",
        one=True,
    )["n"] or 0
    open_count = query(
        "SELECT COUNT(*) n FROM tasks WHERE done=0", one=True
    )["n"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("FOCUS TIME", f"{total_minutes / 60:.1f} hrs", "Tracked sessions")
    c2.metric("QUIZZES TAKEN", quiz_count, "Knowledge checks")
    c3.metric("AVERAGE SCORE", f"{average_score:.0f}%", "Across saved quizzes")
    c4.metric("OPEN TASKS", open_count, "Keep your momentum")

    st.write("")
    left, right = st.columns([1.65, 1])

    with left:
        st.markdown("### ◈ Your learning rhythm")
        sessions = query(
            """
            SELECT date(created) day, SUM(minutes) minutes
            FROM study_sessions
            WHERE date(created)>=date('now','-6 days')
            GROUP BY date(created)
            ORDER BY day
            """
        )
        frame = pd.DataFrame([dict(row) for row in sessions])
        if frame.empty:
            frame = pd.DataFrame({
                "day": [
                    (date.today() - timedelta(days=i)).isoformat()
                    for i in range(6, -1, -1)
                ],
                "minutes": [0] * 7,
            })

        fig = px.area(
            frame, x="day", y="minutes", markers=True,
            color_discrete_sequence=["#54e2e8"],
        )
        st.plotly_chart(chart_theme(fig, 290), use_container_width=True)

    with right:
        st.markdown("### ✧ AI learning signal")
        open_tasks = query(
            "SELECT title,subject,due FROM tasks WHERE done=0 ORDER BY due LIMIT 3"
        )
        if open_tasks:
            st.markdown('<div class="panel">', unsafe_allow_html=True)
            st.markdown("**Your next best move**")
            for task in open_tasks:
                st.markdown(
                    f"- **{escape(task['title'])}** · "
                    f"{escape(task['subject'] or 'General')}"
                )
            st.markdown(
                '<p class="small-muted">Finish one focused task before switching subjects.</p></div>',
                unsafe_allow_html=True,
            )
        else:
            st.info("Add a task in Study Planner and your next-step guidance will appear here.")

    st.markdown("### ⟡ Today's mission")
    tasks = query(
        """
        SELECT * FROM tasks WHERE done=0
        ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
        due LIMIT 5
        """
    )
    if tasks:
        for task in tasks:
            col_a, col_b = st.columns([5, 1])
            col_a.markdown(
                f"**{escape(task['title'])}** · "
                f"{escape(task['subject'] or 'General')} · "
                f"{escape(task['priority'] or 'Normal')} priority"
            )
            if col_b.button("Complete", key=f"overview_done_{task['id']}"):
                execute("UPDATE tasks SET done=1 WHERE id=?", (task["id"],))
                st.rerun()
    else:
        st.caption("No pending tasks. Add a learning mission in your planner.")

    st.markdown("### ⌘ Quick actions")
    col_a, col_b, col_c = st.columns(3)
    if col_a.button("Upload study PDF", use_container_width=True):
        st.session_state.quick_page = "▤  PDF Library"
        st.rerun()
    if col_b.button("Generate a quiz", use_container_width=True):
        st.session_state.quick_page = "⚡  Quiz Studio"
        st.rerun()
    if col_c.button("Ask your AI tutor", use_container_width=True):
        st.session_state.quick_page = "◉  AI Tutor"
        st.rerun()


# ============================================================
# PAGE: AI STUDY HUB
# ============================================================

elif page.startswith("⌘"):
    title_block(
        "YOUR PERSONAL LEARNING COMMAND CENTER",
        "AI Study Hub",
        "One intelligent workspace to understand your progress, stay focused and achieve your learning goals.",
    )

    total_sessions = query("SELECT COUNT(*) n FROM study_sessions", one=True)["n"]
    total_minutes = query(
        "SELECT COALESCE(SUM(minutes),0) n FROM study_sessions", one=True
    )["n"]
    total_quizzes = query("SELECT COUNT(*) n FROM quiz_results", one=True)["n"]
    average_score = query(
        "SELECT AVG(100.0*score/NULLIF(total,0)) a FROM quiz_results",
        one=True,
    )["a"] or 0
    mastered_topics = query(
        """
        SELECT COUNT(DISTINCT topic) n FROM quiz_results
        WHERE total>0 AND (100.0*score/total)>=80
        """,
        one=True,
    )["n"]
    completed = query("SELECT COUNT(*) n FROM tasks WHERE done=1", one=True)["n"]
    pending = query("SELECT COUNT(*) n FROM tasks WHERE done=0", one=True)["n"]

    profile_row = get_profile()
    weekly_goal_hours = int(profile_row["goal"] or 3) * 7
    weekly_minutes = query(
        """
        SELECT COALESCE(SUM(minutes),0) n FROM study_sessions
        WHERE date(created)>=date('now','-6 days')
        """,
        one=True,
    )["n"]
    weekly_progress = min(weekly_minutes / (weekly_goal_hours * 60), 1.0)

    st.markdown("### ◈ Your learning overview")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("STUDY SESSIONS", total_sessions, "Total recorded sessions")
    m2.metric("FOCUS HOURS", f"{total_minutes / 60:.1f}", "Time invested in learning")
    m3.metric("QUIZ PERFORMANCE", f"{average_score:.0f}%", f"{total_quizzes} quizzes completed")
    m4.metric("TOPICS MASTERED", mastered_topics, "Topics with 80%+ quiz scores")

    st.write("")
    left, right = st.columns([1.4, 1])

    with left:
        st.markdown("### 🎯 Your weekly learning goal")
        st.markdown(
            f"""
            <div class="panel">
                <div class="eyebrow">WEEKLY FOCUS TARGET</div>
                <h2 style="font-size:30px;margin:10px 0;">{weekly_minutes // 60}h {weekly_minutes % 60}m</h2>
                <p class="small-muted">Target: {weekly_goal_hours} hours per week</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(weekly_progress)
        st.caption(f"{weekly_progress * 100:.0f}% of your weekly goal completed")

        st.write("")
        st.markdown("### ✦ Your learning workflow")
        workflow = [
            ("01", "Collect knowledge", "Bring your PDFs, textbooks and study notes into your personal library.", "#54E2E8"),
            ("02", "Understand deeply", "Use summaries, document conversations and AI tutoring to understand difficult concepts.", "#9B8CFF"),
            ("03", "Practice actively", "Strengthen your memory through quizzes, flashcards and regular revision.", "#42D6A4"),
            ("04", "Measure improvement", "Track your study time, quiz performance and learning progress.", "#F5B942"),
        ]
        for number, heading, description, accent in workflow:
            st.markdown(
                f"""
                <div class="panel" style="margin-bottom:12px;display:flex;gap:16px;align-items:flex-start;">
                    <div style="min-width:42px;height:42px;border-radius:12px;background:{accent}22;color:{accent};display:flex;align-items:center;justify-content:center;font-weight:800;">{number}</div>
                    <div><h4 style="margin:0 0 5px 0;">{heading}</h4>
                    <p class="small-muted" style="margin:0;">{description}</p></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with right:
        st.markdown("### ✧ AI learning insights")
        if total_quizzes == 0:
            insight_title = "Your learning journey starts here"
            insight = "You haven't completed a quiz yet. Start with a short knowledge check to discover your learning strengths."
        elif average_score >= 80:
            insight_title = "You're building strong knowledge"
            insight = f"Excellent work! Your average quiz score is {average_score:.0f}%. Keep challenging yourself with more advanced questions."
        elif average_score >= 50:
            insight_title = "Your next opportunity to improve"
            insight = f"Your current average is {average_score:.0f}%. Review incorrect answers and revisit concepts that need more practice."
        else:
            insight_title = "Let's strengthen your foundations"
            insight = f"Your current average is {average_score:.0f}%. Try smaller study sessions, review the basics and practice similar questions."

        st.markdown(
            f"""
            <div class="panel" style="border-color:rgba(84,226,232,.35);">
                <div class="eyebrow">✦ PERSONALIZED LEARNING SIGNAL</div>
                <h3 style="margin-top:12px;">{insight_title}</h3>
                <p class="small-muted">{insight}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.write("")
        st.markdown("### ⟡ Today's study mission")
        today_tasks = query(
            """
            SELECT * FROM tasks WHERE done=0 AND (due IS NULL OR due<=?)
            ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
            due LIMIT 5
            """,
            (date.today().isoformat(),),
        )
        if today_tasks:
            for task in today_tasks:
                with st.container(border=True):
                    st.markdown(f"**{escape(task['title'])}**")
                    st.caption(
                        f"{escape(task['subject'] or 'General')} · "
                        f"{escape(task['priority'] or 'Normal')} priority · "
                        f"Due {escape(task['due'] or 'Not set')}"
                    )
                    if st.button("✓ Mark complete", key=f"hub_done_{task['id']}", use_container_width=True):
                        execute("UPDATE tasks SET done=1 WHERE id=?", (task["id"],))
                        st.rerun()
        else:
            st.success("You're all caught up! Add a new learning task whenever you're ready.")

        st.write("")
        st.markdown("### ◈ Your consistency")
        total_task_count = completed + pending
        task_progress = completed / total_task_count if total_task_count else 0
        st.markdown(
            f"""
            <div class="panel">
                <div class="eyebrow">TASK COMPLETION</div>
                <h2 style="font-size:30px;margin:10px 0;">{completed} / {total_task_count}</h2>
                <p class="small-muted">Learning tasks completed</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(task_progress)
        st.caption(f"{completed} completed · {pending} remaining")

    st.markdown(
        """
        <div class="hero" style="margin-top:15px;">
            <div class="eyebrow">✦ YOUR NEXT BREAKTHROUGH</div>
            <h2>Learn smarter. Every single day.</h2>
            <p>Your learning tools are organized in the left sidebar. Choose a tool, complete a focused session, and watch your progress grow.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# PAGE: PDF LIBRARY
# ============================================================

# ============================================================
# PAGE: PDF LIBRARY
# ============================================================

elif page.startswith("▤"):
    title_block(
        "DOCUMENT KNOWLEDGE BASE",
        "PDF Library",
        "Upload course material and use it throughout your study workflow.",
    )

    
    upload = st.file_uploader(
        "Upload your study material",
        type=["pdf", "png", "jpg", "jpeg", "webp", "pptx"],
        key="study_material_uploader",
        help="Supported files: PDF, JPG, PNG, WEBP and PPTX.",
    )

    if upload is not None:
        extension = Path(upload.name).suffix.lower()

        if extension in [".png", ".jpg", ".jpeg", ".webp"]:
            st.markdown("### Picture preview")
            st.image(upload, use_container_width=True)

            if st.button(
                "Import Picture Text",
                type="primary",
                key="import_picture_text",
            ):
                save_document(upload)

            image_question = st.text_area(
                "What do you want StudyMate AI to explain?",
                placeholder="For example: Solve this question step by step.",
                key="image_question",
            )

            if st.button("Analyze picture with AI", type="primary"):
                with st.spinner("StudyMate AI is analyzing your picture..."):
                    image_answer = ask_ai_about_image(
                        upload,
                        image_question,
                    )

                if image_answer:
                    st.session_state.image_answer = image_answer

            if st.session_state.get("image_answer"):
                st.markdown("### ✧ StudyMate AI Explanation")
                st.markdown(st.session_state.image_answer)

        else:
            if st.button(
                "Import study material",
                type="primary",
                key="import_study_material_button",
            ):
                if extension == ".pdf":
                    save_document(upload)

                elif extension == ".pptx":
                    save_pptx_document(upload)


    # Display saved-document loading messages
    if st.session_state.get("document_load_notice"):
        st.success(st.session_state.pop("document_load_notice"))

    if st.session_state.get("document_load_error"):
        st.error(st.session_state.pop("document_load_error"))

    # Active document preview
    if current_doc():
        active_name = st.session_state.get(
            "document_name",
            "Uploaded PDF",
        )

        extracted_text = current_doc()

        st.success(
            f"Active document: {active_name} · "
            f"{len(extracted_text):,} characters"
        )

        with st.expander("Preview extracted text", expanded=True):
            st.markdown("### Extracted Document")

            
            st.components.v1.html(
                f"""
                <div id="pdf-box" style="
                    height: 500px;
                    overflow-y: auto;
                    background: #101b30;
                    color: white;
                    padding: 20px;
                    border-radius: 12px;
                    font-size: 15px;
                    line-height: 1.8;
                    white-space: pre-wrap;
                    overflow-wrap: anywhere;
                    box-sizing: border-box;
                ">
                    <div id="pdf-text">{escape(extracted_text)}</div>
                </div>

                <div style="
                    display: flex;
                    justify-content: flex-end;
                    align-items: center;
                    flex-wrap: wrap;
                    gap: 10px;
                    margin-top: 12px;
                    padding-bottom: 8px;
                ">
                    <span id="copy-status"
                        style="color: #54e2e8; font-size: 13px;">
                    </span>

                    <button onclick="copyPdfText()"
                        title="Copy PDF text"
                        style="
                            background: #14243d;
                            color: #ffffff;
                            border: 1px solid #54e2e8;
                            padding: 9px 16px;
                            border-radius: 9px;
                            cursor: pointer;
                            font-size: 14px;
                        ">
                        📋 Copy
                    </button>

                    <button onclick="scrollPdf('top')"
                        title="Scroll to top"
                        style="
                            background: #14243d;
                            color: #ffffff;
                            border: 1px solid #54e2e8;
                            padding: 9px 16px;
                            border-radius: 9px;
                            cursor: pointer;
                            font-size: 14px;
                        ">
                        ⬆️
                    </button>

                    <button onclick="scrollPdf('bottom')"
                        title="Scroll to bottom"
                        style="
                            background: #14243d;
                            color: #ffffff;
                            border: 1px solid #54e2e8;
                            padding: 9px 16px;
                            border-radius: 9px;
                            cursor: pointer;
                            font-size: 14px;
                        ">
                        ⬇️
                    </button>
                </div>

                <script>
                function scrollPdf(direction) {{
                    const box = document.getElementById("pdf-box");

                    const target = direction === "top"
                        ? 0
                        : box.scrollHeight;

                    box.scrollTo({{
                        top: target,
                        behavior: "smooth"
                    }});
                }}

                function copyPdfText() {{
                    const text = document.getElementById("pdf-text").innerText;
                    const status = document.getElementById("copy-status");

                    if (navigator.clipboard && navigator.clipboard.writeText) {{
                        navigator.clipboard.writeText(text)
                            .then(() => {{
                                status.textContent = "Copied!";
                            }})
                            .catch(() => {{
                                fallbackCopy(text, status);
                            }});
                    }} else {{
                        fallbackCopy(text, status);
                    }}
                }}

                function fallbackCopy(text, status) {{
                    const area = document.createElement("textarea");
                    area.value = text;
                    document.body.appendChild(area);
                    area.select();

                    try {{
                        document.execCommand("copy");
                        status.textContent = "Copied!";
                    }} catch (error) {{
                        status.textContent = "Copy failed";
                    }}

                    document.body.removeChild(area);
                }}
                </script>
                """,
                height=650,
                scrolling=False,
            )

    # Saved documents
   
    st.markdown("### Saved documents")

    documents = query(
        """
        SELECT id, name, created, length(text) AS chars
        FROM documents
        ORDER BY id DESC
        """
    )

    if documents:
        for document in documents:
            with st.container(border=True):
                col1, col2 = st.columns([8, 1])

                with col1:
                    st.markdown(
                        f"**📄 {escape(document['name'])}**"
                    )

                    st.caption(
                        f"{document['chars']:,} characters · "
                        f"Imported {document['created']}"
                    )

                    st.button(
                        "Load into workspace",
                        key=f"load_{document['id']}",
                        type="primary",
                        on_click=load_saved_document,
                        args=(document["id"],),
                    )

            
                with col2:
                    st.button(
                        "✕",
                        key=f"delete_{document['id']}",
                        help=None,
                        on_click=delete_saved_document,
                        args=(document["id"],),
                        type="secondary",
                    )


    else:
        st.info(
            "No saved documents yet. Upload and import a PDF above."
        )



    # ============================================================
# PAGE: AI SUMMARY
# ============================================================
# ============================================================
# PAGE: AI SUMMARY
# ============================================================

elif page.startswith("✧"):
    title_block(
        "TURN INFORMATION INTO INSIGHT",
        "AI Summary",
        "Create concise, structured notes from your uploaded PDF.",
    )
    if not current_doc():
        st.warning("Upload and import a PDF in PDF Library first.")
    else:
        summary_style = st.selectbox(
            "Summary style",
            ["Quick overview", "Detailed study notes", "Key points and definitions", "Exam revision guide"],
        )
        if st.button("Generate summary", type="primary"):
            prompt = (
                f"Create {summary_style.lower()} from this document. "
                "Use headings and bullet points. Do not add facts not supported by the source.\n\n"
                f"{document_context()}"
            )
            result = ask_ai(prompt)
            if result:
                st.session_state.summary = result
            else:
                st.session_state.summary = (
                    "AI summary could not be generated. Check your OpenRouter settings and try again."
                )

        if st.session_state.get("summary"):
            st.markdown(st.session_state.summary)
            st.download_button(
                "Download summary",
                st.session_state.summary,
                file_name="studymate_summary.md",
            )


# ============================================================
# PAGE: CHAT WITH PDF
# ============================================================

elif page.startswith("◎"):
    title_block(
        "ASK YOUR MATERIAL",
        "Chat with PDF",
        "Get answers grounded in your uploaded document, with page markers where available.",
    )
    if not current_doc():
        st.warning("Upload and import a PDF in PDF Library first.")
    else:
        if "pdf_chat" not in st.session_state:
            st.session_state.pdf_chat = []

        for message in st.session_state.pdf_chat:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        question = st.chat_input("Ask a question about your PDF...")
        if question:
            st.session_state.pdf_chat.append({"role": "user", "content": question})
            prompt = f"""
Answer only from the document below. If the answer is not present,
say you cannot find it in the uploaded material. Cite page labels
such as [Page 3] when available. Be clear and educational.

DOCUMENT:
{document_context()}

QUESTION: {question}
"""
            answer = ask_ai(
                prompt,
                "You are a document-grounded tutor. Never fabricate citations.",
            )
            if not answer:
                answer = "I couldn't get an answer from OpenRouter. Check your API key, model ID, and account limits."
            st.session_state.pdf_chat.append({"role": "assistant", "content": answer})
            st.rerun()


# ============================================================
# PAGE: QUIZ STUDIO
# ============================================================

elif page.startswith("⚡"):
    title_block(
        "ACTIVE RECALL LAB",
        "Quiz Studio",
        "Generate practice questions and track your understanding.",
    )

    topic = st.text_input(
        "Topic or subject",
        placeholder="e.g. Python functions, cell biology...",
    )
    difficulty = st.selectbox(
        "Difficulty",
        ["Beginner", "Intermediate", "Advanced"],
    )
    question_count = st.slider("Number of questions", 3, 10, 5)

    if st.button("Create quiz", type="primary"):
        source = document_context() if current_doc() else ""
        prompt = (
            f"Create {question_count} multiple-choice questions at "
            f"{difficulty} difficulty about {topic}. Use this source "
            "if provided. Return valid JSON array, each item with "
            "question, options (4 strings), answer (exact option), "
            f"explanation.\nSOURCE:\n{source[:12000]}"
        )

        raw = ask_ai(
            prompt,
            "Return only valid JSON. Do not use markdown fences.",
        )

        questions = []
        if raw:
            try:
                questions = json.loads(raw)
                if isinstance(questions, dict):
                    questions = questions.get("questions", [])
                if not isinstance(questions, list):
                    questions = []
            except Exception:
                questions = []

        # Clearly marked fallback: these are simple templates, not AI-generated questions.
        if not questions:
            st.warning("AI quiz generation was unavailable. Creating a basic practice template instead.")
            concepts = [
                sentence.strip()
                for sentence in (source or f"{topic}. {topic} is an important concept in this subject.")
                .replace("\n", " ").split(".")
                if len(sentence.strip()) > 35
            ]
            for index in range(question_count):
                correct = concepts[index % len(concepts)] if concepts else f"{topic} is the subject being studied"
                questions.append({
                    "question": f"Which statement best relates to {topic or 'this topic'}?",
                    "options": [
                        correct,
                        "An unrelated concept",
                        "A contradictory statement",
                        "None of these",
                    ],
                    "answer": correct,
                    "explanation": "Review your notes and compare each option with the key concept.",
                })

        st.session_state.quiz_questions = questions
        st.session_state.quiz_topic = topic or "General"

    if st.session_state.get("quiz_questions"):
        questions = st.session_state.quiz_questions
        st.markdown(f"### {st.session_state.get('quiz_topic', 'Quiz')} · {len(questions)} questions")
        with st.form("quiz_form"):
            answers = []
            for index, question_row in enumerate(questions):
                st.markdown(f"**{index + 1}. {question_row.get('question', 'Question')}**")
                options = question_row.get("options", [])
                answers.append(
                    st.radio(
                        "Choose one",
                        options,
                        key=f"answer_{index}",
                        index=None,
                        label_visibility="collapsed",
                    )
                )
            submitted = st.form_submit_button("Submit answers")

        if submitted:
            score = sum(
                1 for question_row, answer in zip(questions, answers)
                if answer == question_row.get("answer")
            )
            execute(
                "INSERT INTO quiz_results(topic,score,total,created) VALUES(?,?,?,?)",
                (
                    st.session_state.get("quiz_topic", "General"),
                    score,
                    len(questions),
                    datetime.now().isoformat(timespec="minutes"),
                ),
            )
            st.success(
                f"Your score: {score}/{len(questions)} "
                f"({score / len(questions) * 100:.0f}%)"
            )
            for index, (question_row, answer) in enumerate(zip(questions, answers)):
                correct = answer == question_row.get("answer")
                st.markdown(f"**Q{index + 1}: {'Correct ✓' if correct else 'Review this answer'}**")
                st.caption(
                    f"Correct answer: {question_row.get('answer')} · "
                    f"{question_row.get('explanation', '')}"
                )


# ============================================================
# PAGE: FLASHCARDS
# ============================================================

elif page.startswith("▧"):
    title_block(
        "MEMORY WORKOUT",
        "Flashcards",
        "Use active recall to strengthen long-term memory.",
    )

    # Generate flashcards from the active PDF
    if current_doc():
        st.info(
            f"Active source: {st.session_state.get('document_name', 'PDF')} "
            f"· {len(current_doc()):,} characters"
        )

        if st.button("Generate flashcards from active PDF", type="primary"):
            prompt = (
                "Create 8 useful study flashcards from the source below. "
                "Return ONLY a valid JSON array of objects with string keys "
                "'question' and 'answer'. Keep answers concise and faithful to the source.\n\n"
                f"SOURCE:\n{document_context(14000)}"
            )

            raw_cards = ask_ai(
                prompt,
                "You create accurate study flashcards. Return valid JSON only."
            )

            generated_cards = []

            if raw_cards:
                cleaned = raw_cards.strip()

                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1]
                    if cleaned.endswith("```"):
                        cleaned = cleaned[:-3].strip()

                try:
                    parsed = json.loads(cleaned)

                    if isinstance(parsed, dict):
                        parsed = parsed.get(
                            "flashcards",
                            parsed.get("cards", [])
                        )

                    if isinstance(parsed, list):
                        generated_cards = [
                            item for item in parsed
                            if isinstance(item, dict)
                            and str(item.get("question", "")).strip()
                            and str(item.get("answer", "")).strip()
                        ]

                except (json.JSONDecodeError, TypeError):
                    generated_cards = []

            if generated_cards:
                now = datetime.now().isoformat(timespec="minutes")

                with conn() as connection:
                    connection.executemany(
                        "INSERT INTO flashcards(question,answer,subject,created) VALUES(?,?,?,?)",
                        [
                            (
                                str(item["question"]).strip(),
                                str(item["answer"]).strip(),
                                st.session_state.get("document_name", "PDF"),
                                now,
                            )
                            for item in generated_cards
                        ],
                    )
                    connection.commit()

                st.success(
                    f"Created and saved {len(generated_cards)} flashcards from your PDF."
                )
                st.rerun()

            else:
                st.error(
                    "Flashcards could not be generated. Check the OpenRouter API key, "
                    "model ID, and account limits, then try again."
                )

    else:
        st.caption(
            "Load a PDF in PDF Library to generate flashcards from its content."
        )

    # Add a new flashcard manually
    with st.form("new_card"):
        question = st.text_input("Front · Question or term")
        answer = st.text_area("Back · Answer or explanation")
        subject = st.text_input(
            "Subject",
            placeholder="e.g. Computer Science"
        )
        add_card = st.form_submit_button("Save flashcard")

    if add_card and question.strip() and answer.strip():
        execute(
            "INSERT INTO flashcards(question,answer,subject,created) VALUES(?,?,?,?)",
            (
                question.strip(),
                answer.strip(),
                subject.strip(),
                datetime.now().isoformat(timespec="minutes"),
            ),
        )
        st.success("Flashcard saved.")
        st.rerun()

    elif add_card:
        st.warning("Please enter both the front and the back of the card.")

    # Display the flashcard deck
    cards = query("SELECT * FROM flashcards ORDER BY id DESC")

    st.markdown(f"### Your deck · {len(cards)} cards")

    if cards:
        st.markdown("#### Choose a flashcard")

        # Remember the selected card
        card_ids = [card["id"] for card in cards]

        if (
            "selected_flashcard_id" not in st.session_state
            or st.session_state.selected_flashcard_id not in card_ids
        ):
            st.session_state.selected_flashcard_id = card_ids[0]

        # Create clickable numbered tiles
        columns = st.columns(4)

        for i, flashcard in enumerate(cards):
            with columns[i % 4]:
                is_selected = (
                    flashcard["id"]
                    == st.session_state.selected_flashcard_id
                )

                if st.button(
                    f"{'✓ ' if is_selected else '✦ '}{i + 1}",
                    key=f"flashcard_tile_{flashcard['id']}",
                    use_container_width=True,
                    type="primary" if is_selected else "secondary",
                ):
                    st.session_state.selected_flashcard_id = flashcard["id"]
                    st.session_state.reveal_card_id = None
                    st.rerun()

        # Find the selected flashcard
        card = next(
            c for c in cards
            if c["id"] == st.session_state.selected_flashcard_id
        )

        # Show the selected card
        st.markdown(
            f"""
            <div class="panel">
                <div class="eyebrow">{escape(card['subject'] or 'GENERAL')}</div>
                <h3>{escape(card['question'])}</h3>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Reveal or hide the answer
        if st.session_state.get("reveal_card_id") == card["id"]:
            st.info(card["answer"])

            if st.button("Hide answer", key="hide_flashcard_answer"):
                st.session_state.reveal_card_id = None
                st.rerun()

        else:
            if st.button("Reveal answer", key="reveal_flashcard_answer"):
                st.session_state.reveal_card_id = card["id"]
                st.rerun()

    else:
        st.info("Create your first flashcard above.")


# ============================================================
# PAGE: AI TUTOR
# ============================================================

elif page.startswith("◉"):
    title_block(
        "YOUR PERSONAL LEARNING GUIDE",
        "AI Study Tutor",
        "Ask questions, explore concepts and learn at your own pace.",
    )
    subject = st.text_input("What are you studying?", placeholder="e.g. Machine learning")
    level = st.selectbox("Explain at this level", ["Beginner", "School", "University", "Advanced"])

    if "tutor_chat" not in st.session_state:
        st.session_state.tutor_chat = []

    for message in st.session_state.tutor_chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    tutor_prompt = st.chat_input("Ask your tutor anything...")
    if tutor_prompt:
        st.session_state.tutor_chat.append({"role": "user", "content": tutor_prompt})
        tutor_answer = ask_ai(
            f"Student level: {level}. Subject: {subject}. "
            "Explain with a simple example, then check understanding with one short question.\n"
            f"Question: {tutor_prompt}"
        )
        if not tutor_answer:
            tutor_answer = "I couldn't get a response from OpenRouter. Check your API key, model ID, and account limits."
        st.session_state.tutor_chat.append({"role": "assistant", "content": tutor_answer})
        st.rerun()


# ============================================================
# PAGE: STUDY PLANNER
# ============================================================

elif page.startswith("▱"):
    title_block(
        "PLAN WITH INTENTION",
        "Study Planner",
        "Turn your goals into small, achievable learning sessions.",
    )
    with st.form("task_form"):
        task_title = st.text_input("What do you want to accomplish?", placeholder="e.g. Revise linked lists")
        task_subject = st.text_input("Subject")
        due_date = st.date_input("Due date", value=date.today())
        priority = st.selectbox("Priority", ["High", "Medium", "Low"])
        add_task = st.form_submit_button("＋ Add learning task")

    if add_task and task_title.strip():
        execute(
            "INSERT INTO tasks(title,subject,due,priority,created) VALUES(?,?,?,?,?)",
            (
                task_title.strip(),
                task_subject.strip(),
                due_date.isoformat(),
                priority,
                datetime.now().isoformat(timespec="minutes"),
            ),
        )
        st.success("Task added.")
    elif add_task:
        st.warning("Please enter a task description.")

    all_tasks = query("SELECT * FROM tasks ORDER BY done, due")
    if all_tasks:
        st.markdown("### Your tasks")
        for task in all_tasks:
            col_a, col_b, col_c = st.columns([5, 1, 1])
            col_a.markdown(
                f"**{escape(task['title'])}**  \n"
                f"<span class='small-muted'>"
                f"{escape(task['subject'] or 'General')} · "
                f"Due {escape(task['due'] or 'Not set')} · "
                f"{escape(task['priority'] or 'Normal')} priority"
                f"</span>",
                unsafe_allow_html=True,
            )
            if col_b.button("Undo" if task["done"] else "Done", key=f"toggle_{task['id']}"):
                execute(
                    "UPDATE tasks SET done=? WHERE id=?",
                    (0 if task["done"] else 1, task["id"]),
                )
                st.rerun()
            if col_c.button("✕", key=f"delete_{task['id']}"):
                execute("DELETE FROM tasks WHERE id=?", (task["id"],))
                st.rerun()
            st.divider()

    st.markdown("### Log a study session")
    with st.form("session_form"):
        session_subject = st.text_input("Study subject", key="session_subject")
        minutes = st.number_input("Minutes studied", min_value=5, max_value=600, value=30, step=5)
        save_session = st.form_submit_button("Save session")
    if save_session:
        execute(
            "INSERT INTO study_sessions(subject,minutes,created) VALUES(?,?,?)",
            (
                session_subject.strip(),
                int(minutes),
                datetime.now().isoformat(timespec="minutes"),
            ),
        )
        st.success("Study session recorded.")


# ============================================================
# PAGE: LEARNING ANALYTICS
# ============================================================

elif page.startswith("⌁"):
    title_block(
        "MEASURE YOUR MOMENTUM",
        "Learning Analytics",
        "Understand your habits, celebrate progress and spot opportunities to improve.",
    )
    results = query("SELECT * FROM quiz_results ORDER BY id")
    sessions = query("SELECT * FROM study_sessions ORDER BY id")

    if results:
        frame = pd.DataFrame([dict(row) for row in results])
        frame["percent"] = 100 * frame["score"] / frame["total"].replace(0, pd.NA)
        col_a, col_b = st.columns(2)
        col_a.metric("Quizzes completed", len(frame))
        col_b.metric("Average score", f"{frame['percent'].mean():.0f}%")
        fig = px.line(
            frame, x="id", y="percent", markers=True,
            color_discrete_sequence=["#9b8cff"],
            labels={"id": "Attempt", "percent": "Score (%)"},
        )
        st.markdown("### Quiz score trend")
        st.plotly_chart(chart_theme(fig), use_container_width=True)
        st.markdown("### Results history")
        st.dataframe(
            frame[["topic", "score", "total", "percent", "created"]],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Complete a quiz to start building your performance analytics.")

    if sessions:
        session_frame = pd.DataFrame([dict(row) for row in sessions])
        st.markdown("### Study time by subject")
        by_subject = (
            session_frame.groupby("subject", dropna=False)["minutes"]
            .sum()
            .reset_index()
        )
        fig = px.bar(
            by_subject, x="subject", y="minutes", color="minutes",
            color_continuous_scale=["#23647c", "#54e2e8"],
        )
        st.plotly_chart(chart_theme(fig), use_container_width=True)
    else:
        st.caption("Log study sessions in your planner to see time analytics.")


# ============================================================
# PAGE: PROFILE
# ============================================================

elif page.startswith("⚙"):
    title_block(
        "MAKE IT YOURS",
        "Student Profile",
        "Personalize your learning workspace.",
    )
    profile_row = get_profile()
    with st.form("profile_form"):
        new_name = st.text_input("Display name", profile_row["name"] or "Student")
        daily_goal = st.number_input(
            "Daily study goal (hours)", 1, 12,
            int(profile_row["goal"] or 3),
        )
        learning_focus = st.text_input("Current learning focus", profile_row["focus"] or "")
        save_profile = st.form_submit_button("Save profile")

    if save_profile:
        execute(
            "UPDATE profile SET name=?,goal=?,focus=? WHERE id=1",
            (new_name.strip() or "Student", int(daily_goal), learning_focus.strip()),
        )
        st.success("Profile updated.")
        st.rerun()


# ============================================================
# FOOTER
# ============================================================

st.markdown(
    """
    <br><hr>
    <p style="text-align:center;color:#bdcce0;font-size:12px;letter-spacing:.08em;">
        ✦ STUDYMATE AI · LEARN SMARTER. UNDERSTAND DEEPER. ACHIEVE MORE.
    </p>
    """,
    unsafe_allow_html=True,
)
