
from modules.ai_helper import ask_ai


def summarize_text(
    text,
    study_mode="Pakistan",
    study_level="Undergraduate",
    subject="General",
    language="English",
    learning_goal="Exam Preparation",
    explanation_style="Simple and Easy"
):

    if not text or not text.strip():
        return "No text available to summarize."

    text = text[:12000]

    prompt = f"""
    You are StudyMate AI, a personalized educational tutor.

    STUDENT PROFILE:
    Education System: {study_mode}
    Education Level: {study_level}
    Subject: {subject}
    Preferred Language: {language}
    Learning Goal: {learning_goal}
    Explanation Style: {explanation_style}

    Create a personalized study summary using the
    following study material.

    REQUIREMENTS:
    1. Match the student's education level.
    2. Use the selected language.
    3. Explain difficult concepts clearly.
    4. Highlight important definitions.
    5. Include key points and examples.
    6. Include important exam facts where relevant.
    7. Use headings and bullet points.
    8. Do not invent information outside the material.

    STUDY MATERIAL:
    {text}

    Create the personalized summary now.
    """

    return ask_ai(prompt)
