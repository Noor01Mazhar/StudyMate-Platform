"""AI Homework Solver for StudyMate AI."""

from modules.ai_helper import ask_ai


def solve_homework(
    question: str,
    subject: str = "General",
    reference_text: str = "",
    language: str = "English",
    study_mode: str = "Pakistan",
    study_level: str = "Undergraduate (BS)",
    explanation_style: str = "Step by Step",
) -> str:
    """Generate a student-friendly, step-by-step homework explanation."""
    question = (question or "").strip()
    if not question:
        raise ValueError("Please enter your homework question.")

    subject = (subject or "General").strip()
    reference_text = (reference_text or "").strip()[:12000]

    if reference_text:
        source_instruction = (
            "Use the supplied study material as the primary reference. "
            "If the answer is not supported by it, clearly say so before adding "
            "any general explanation. Do not invent facts or quotations."
        )
        source_block = f"\n\nSTUDY MATERIAL:\n{reference_text}"
    else:
        source_instruction = (
            "Answer using reliable general knowledge. If the question is ambiguous "
            "or lacks information, state what is missing instead of guessing."
        )
        source_block = ""

    prompt = f"""
You are StudyMate AI's Homework Solver, a patient educational tutor.
Help the student understand how to solve the problem rather than only giving a final answer.

STUDENT CONTEXT
- Subject: {subject}
- Education system: {study_mode}
- Education level: {study_level}
- Preferred language: {language}
- Explanation preference: {explanation_style}

HOMEWORK QUESTION
{question}
{source_block}

INSTRUCTIONS
1. {source_instruction}
2. Explain at the student's education level, using clear and accessible wording.
3. Use the requested language. Keep technical terms in English when that improves clarity, and explain them.
4. For calculation or mathematics: show the formula, substitute values, calculate each step, and include units where relevant.
5. For programming: explain the logic, provide readable code only when useful, and describe how it works.
6. For theory: define the concept, explain it in logical steps, and give a simple example.
7. Do not claim certainty when uncertain. Never fabricate citations, page numbers, or source references.
8. End with a clearly labelled **Final Answer** and one short **Check Your Understanding** question.

Write a helpful, well-structured answer with headings and numbered steps where appropriate.
""".strip()

    result = ask_ai(prompt)
    if not result or not str(result).strip():
        raise RuntimeError("The AI returned an empty answer. Please try again.")
    return str(result).strip()
