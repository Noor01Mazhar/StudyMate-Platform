
import json
import re
from modules.ai_helper import ask_ai


def generate_mcqs(text, number=10, difficulty="Medium"):

    if not text or not text.strip():
        return []

    # Limit input text
    text = text[:12000]

    # Validate question count
    number = max(1, min(int(number), 20))

    # Validate difficulty
    if difficulty not in ["Easy", "Medium", "Hard"]:
        difficulty = "Medium"

    prompt = f"""
    Create EXACTLY {number} multiple-choice questions
    based only on the following study material.

    Difficulty level: {difficulty}

    Difficulty instructions:
    - Easy: Basic facts and definitions.
    - Medium: Understanding, application, and conceptual questions.
    - Hard: Deeper analysis and challenging concepts.

    Each question must have:
    - One clear question
    - Exactly four different options
    - Exactly one correct answer
    - A short explanation

    Make sure all questions are different.
    Do not repeat questions.

    Return ONLY valid JSON in this format:

    [
      {{
        "question": "What is Python?",
        "options": [
          "Programming language",
          "Database",
          "Browser",
          "Operating system"
        ],
        "answer": "Programming language",
        "explanation": "Python is a programming language."
      }}
    ]

    Generate exactly {number} questions.

    Study material:
    {text}
    """

    response = ask_ai(prompt)

    try:
        if not response:
            return []

        # Extract JSON from AI response
        match = re.search(r"\[.*\]", response, re.DOTALL)

        if not match:
            return []

        questions = json.loads(match.group())

        # Validate and clean questions
        if not isinstance(questions, list):
            return []

        valid_questions = []

        for q in questions:
            if not isinstance(q, dict):
                continue

            if not all(key in q for key in [
                "question", "options", "answer", "explanation"
            ]):
                continue

            if not isinstance(q["options"], list):
                continue

            if len(q["options"]) != 4:
                continue

            if q["answer"] not in q["options"]:
                continue

            valid_questions.append(q)

        return valid_questions[:number]

    except (json.JSONDecodeError, TypeError, AttributeError):
        return []
