
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="StudyMate AI | Dashboard",
    page_icon="📚",
    layout="wide"
)

# ---------- CUSTOM DESIGN ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #F5F7FC;
}

.block-container {
    padding: 2rem 2.5rem;
    max-width: 1500px;
}

h1, h2, h3 {
    color: #17365D;
    font-weight: 750;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E3EAF4;
    padding: 20px;
    border-radius: 15px;
}

[data-testid="stSidebar"] {
    background: #112747;
}

[data-testid="stSidebar"] * {
    color: white;
}

div.stButton > button {
    border-radius: 10px;
    border: none;
    background: #3978D5;
    color: white;
    font-weight: 600;
    min-height: 42px;
}

div.stButton > button:hover {
    background: #245BAA;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ---------- SIDEBAR ----------
with st.sidebar:
    st.markdown("# 🎓 StudyMate AI")
    st.caption("Your Personal AI Learning Space")
    st.divider()

    page = st.radio(
        "MAIN MENU",
        [
            "🏠 Home",
            "📚 Study Hub",
            "🗓️ Study Planner",
            "📊 Progress",
            "👤 Profile"
        ]
    )

    st.divider()
    st.caption("LEARNING TOOLS")

    st.markdown("""
    📄 PDF Reader

    ✨ AI Summary

    💬 Chat with PDF

    🎯 Quiz Generator

    🧠 Flashcards

    🤖 AI Study Tutor
    """)

    st.divider()
    st.caption("StudyMate AI • Your learning partner")

# ---------- HEADER ----------
st.markdown("## Good morning, Student! 👋")
st.markdown(
    "Welcome back. Let's make today a productive learning day."
)

st.markdown("### ✨ Your learning overview")

# ---------- METRICS ----------
c1, c2, c3, c4 = st.columns(4)

c1.metric("📚 Study Hours", "18.5 hrs", "+2.5 hrs")
c2.metric("🎯 Quizzes Completed", "24", "+4")
c3.metric("⭐ Average Score", "86%", "+6%")
c4.metric("🔥 Study Streak", "7 days", "+1 day")

st.write("")

# ---------- MAIN CONTENT ----------
left, right = st.columns([1.7, 1])

with left:
    st.markdown("### 📈 Weekly Learning Activity")

    # Demo data: replace with database records
    data = pd.DataFrame({
        "Day": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "Hours": [2, 3, 1.5, 4, 2.5, 3.5, 2]
    })

    fig = px.area(
        data,
        x="Day",
        y="Hours",
        markers=True,
        color_discrete_sequence=["#3978D5"]
    )

    fig.update_layout(
        height=300,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=10, t=20, b=10),
        showlegend=False,
        yaxis_title="Study hours",
        xaxis_title=""
    )

    st.plotly_chart(fig, use_container_width=True)

with right:
    st.markdown("### 🎯 Learning Goal")

    st.markdown("**Weekly target: 25 hours**")
    st.progress(0.74)

    st.markdown("18.5 / 25 hours completed")

    st.divider()

    st.markdown("### 🧠 AI Study Insight")

    st.info(
        "You're making good progress! "
        "Try spending more time revising your weakest topics."
    )

# ---------- TODAY'S TASKS ----------
st.markdown("### 📅 Today's Learning Mission")

tasks = [
    "Revise Data Structures",
    "Complete Python Quiz",
    "Read Chapter 3 PDF",
    "Review Flashcards"
]

for task in tasks:
    st.checkbox(task, key="task_" + task)

# ---------- QUICK ACCESS ----------
st.markdown("### 🚀 Explore Your AI Learning Tools")

a, b, c = st.columns(3)

with a:
    st.markdown("#### 📄 PDF Reader")
    st.caption("Upload and understand your notes.")
    if st.button("Open PDF Reader", key="pdf"):
        st.info("Connect this button to your PDF Reader page.")

with b:
    st.markdown("#### ✨ AI Summary")
    st.caption("Generate clear study notes.")
    if st.button("Generate Summary", key="summary"):
        st.info("Connect this button to your AI Summary page.")

with c:
    st.markdown("#### 🎯 Quiz Generator")
    st.caption("Test your knowledge.")
    if st.button("Start Quiz", key="quiz"):
        st.info("Connect this button to your Quiz Generator page.")

st.divider()
st.caption("© 2026 StudyMate AI | Learn Smarter. Achieve More.")
