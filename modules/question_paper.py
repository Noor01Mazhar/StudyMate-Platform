
import json
import re
from modules.ai_helper import ask_ai


def generate_question_paper(
    text,
    subject="General",
    level="",
    education_system="",
    language="English",
    mcq_count=5,
    short_count=5,
    long_count=3
):
    if not text or not text.strip():
        return None

    # Limit source material
    text = text[:12000]

    prompt = f"""
You are an experienced examination paper setter.

Create an examination question paper using ONLY the
provided study material.

STUDENT DETAILS:
Subject: {subject}
Education level: {level}
Education system: {education_system}
Language: {language}

QUESTION REQUIREMENTS:
- Generate exactly {mcq_count} MCQs.
- Generate exactly {short_count} short questions.
- Generate exactly {long_count} long questions.
- Every question must be directly related to the supplied material.
- Do not introduce outside topics or general knowledge.
- Do not mix unrelated subjects or topics.
- Do not repeat questions.
- Match the difficulty to the education level.
- Use clear and academically appropriate language.
- If the material does not contain enough information,
  do not invent facts. Generate questions only from
  information that is actually available.

MCQ REQUIREMENTS:
- Each MCQ must have exactly four options.
- Only one option must be correct.
- The answer must match one of the four options.
- Include a brief explanation based on the material.

Return ONLY valid JSON in this structure:

{{
    "title": "Question Paper",
    "subject": "{subject}",
    "mcqs": [
        {{
            "question": "Question?",
            "options": [
                "Option A",
                "Option B",
                "Option C",
                "Option D"
            ],
            "answer": "Option A",
            "explanation": "Explanation"
        }}
    ],
    "short_questions": [
        {{
            "question": "Question?",
            "answer": "Expected answer"
        }}
    ],
    "long_questions": [
        {{
            "question": "Question?",
            "answer": "Expected detailed answer"
        }}
    ]
}}

IMPORTANT:
- Do not write anything outside the JSON.
- Do not add questions unrelated to the study material.
- Write all content in {language}.

STUDY MATERIAL:
{text}
"""

    try:
        response = ask_ai(prompt)

        if not response:
            return None

        response = response.strip()

        # Remove Markdown code fences
        response = re.sub(
            r"```(?:json)?",
            "",
            response,
            flags=re.IGNORECASE
        )
        response = response.replace("```", "").strip()

        # Extract JSON
        start = response.find("{")
        end = response.rfind("}")

        if start == -1 or end == -1:
            return None

        paper = json.loads(response[start:end + 1])

        if not isinstance(paper, dict):
            return None

        # Check required sections
        required_sections = [
            "mcqs",
            "short_questions",
            "long_questions"
        ]

        for section in required_sections:
            if not isinstance(paper.get(section), list):
                return None

        # Check requested question counts
        if len(paper["mcqs"]) != mcq_count:
            return None

        if len(paper["short_questions"]) != short_count:
            return None

        if len(paper["long_questions"]) != long_count:
            return None

        # Validate MCQs
        for mcq in paper["mcqs"]:
            if not isinstance(mcq, dict):
                return None

            if len(mcq.get("options", [])) != 4:
                return None

            if mcq.get("answer") not in mcq["options"]:
                return None

        paper.setdefault("title", "Question Paper")
        paper.setdefault("subject", subject)

        return paper

    except (json.JSONDecodeError, TypeError, ValueError):
        return None

    except Exception as e:
        print("Question paper generation error:", e)
        return None
