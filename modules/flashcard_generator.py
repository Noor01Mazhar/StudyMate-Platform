
import streamlit as st
import json
import re
from modules.ai_helper import ask_ai


def generate_flashcards(
    text,
    number=10,
    study_level="Undergraduate",
    subject="General",
    language="English"
):
    if not text or not text.strip():
        return []

    prompt = f"""
You are an expert AI study assistant.

Create exactly {number} flashcards from the provided study material.

Student level: {study_level}
Subject: {subject}
Language: {language}

Rules:
1. Create clear questions.
2. Provide accurate, short answers.
3. Cover important concepts.
4. Avoid duplicate questions.
5. Return ONLY valid JSON.

Required format:
[
    {{
        "question": "What is Python?",
        "answer": "Python is a programming language."
    }}
]

Study material:
{text[:12000]}
"""

    try:
        response = ask_ai(prompt)

        match = re.search(r"\[.*\]", response, re.DOTALL)

        if not match:
            return []

        cards = json.loads(match.group())

        return [
            card for card in cards
            if isinstance(card, dict)
            and card.get("question")
            and card.get("answer")
        ]

    except Exception as e:
        st.error(f"Flashcard generation failed: {e}")
        return []
