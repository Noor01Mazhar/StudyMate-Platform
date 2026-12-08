
from modules.ai_helper import ask_ai


def answer_question(
    pdf_text,
    question,
    language="English",
    study_mode="Pakistan",
    study_level="Undergraduate (BS)"
):

    if not pdf_text or not pdf_text.strip():
        return "Please upload a readable PDF first."

    if not question or not question.strip():
        return "Please enter a question."

    pdf_text = pdf_text[:12000]

    prompt = f"""
    You are StudyMate AI, a personalized educational tutor.

    STUDENT PROFILE:
    Education System: {study_mode}
    Education Level: {study_level}
    Preferred Language: {language}

    Answer the student's question using the provided study material.

    Instructions:
    1. Adjust your explanation to the student's education level.
    2. Use simple and clear language.
    3. Give examples when useful.
    4. Explain difficult concepts step by step.
    5. Do not invent information from the PDF.
    6. If the answer is not in the material, say so clearly.
    7. Respond in the selected language.

    STUDY MATERIAL:
    {pdf_text}

    STUDENT QUESTION:
    {question}

    YOUR ANSWER:
    """

    return ask_ai(prompt)
