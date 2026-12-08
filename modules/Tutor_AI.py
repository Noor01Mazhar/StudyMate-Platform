
from modules.ai_helper import ask_ai


def explain_topic(topic, level="Beginner", style="Simple"):
    """Generate a student-friendly explanation of a topic."""

    if not topic or not topic.strip():
        return "Please enter a topic first."

    prompt = f"""
    You are StudyMate AI, a friendly and intelligent study tutor.

    Explain the following topic to a student.

    Topic: {topic}
    Student Level: {level}
    Explanation Style: {style}

    Instructions:
    1. Use simple and clear language.
    2. Explain concepts step by step.
    3. Include practical examples.
    4. Highlight important points.
    5. End with a short summary.

    Make the explanation easy to understand.
    """

    try:
        response = ask_ai(prompt)
        return response

    except Exception as e:
        return f"AI Tutor Error: {str(e)}"
