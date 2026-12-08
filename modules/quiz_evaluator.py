
def evaluate_quiz(questions, user_answers):
    score = 0
    results = []

    for i, question in enumerate(questions):
        correct_answer = question["answer"]
        user_answer = user_answers[i]

        is_correct = user_answer == correct_answer

        if is_correct:
            score += 1

        results.append({
            "question": question["question"],
            "your_answer": user_answer,
            "correct_answer": correct_answer,
            "is_correct": is_correct,
            "explanation": question.get("explanation", "")
        })

    total = len(questions)
    percentage = (score / total * 100) if total else 0

    return {
        "score": score,
        "total": total,
        "percentage": percentage,
        "results": results
    }
