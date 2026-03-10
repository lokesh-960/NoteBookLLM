import json
from models import db, QuizAttempt, Quiz


def calculate_quiz_score(quiz_questions: list, user_answers: list) -> dict:
    """Calculate quiz score and identify weak areas."""
    correct = 0
    total = len(quiz_questions)
    topic_results = {}
    detailed_answers = []

    for i, question in enumerate(quiz_questions):
        user_answer = user_answers[i] if i < len(user_answers) else ''
        is_correct = user_answer == question.get('correct_answer', '')

        topic = question.get('topic', 'General')
        if topic not in topic_results:
            topic_results[topic] = {'correct': 0, 'total': 0}
        topic_results[topic]['total'] += 1

        if is_correct:
            correct += 1
            topic_results[topic]['correct'] += 1

        detailed_answers.append({
            'question': question.get('question', ''),
            'selected': user_answer,
            'correct_answer': question.get('correct_answer', ''),
            'is_correct': is_correct,
            'topic': topic,
            'explanation': question.get('explanation', '')
        })

    score = (correct / total * 100) if total > 0 else 0

    return {
        'score': round(score, 1),
        'correct': correct,
        'total': total,
        'topic_results': topic_results,
        'detailed_answers': detailed_answers
    }


def detect_weak_areas(topic_results: dict) -> list:
    """Detect weak areas from topic results. Weak if accuracy < 50% or incorrect > correct."""
    weak_areas = []
    for topic, data in topic_results.items():
        accuracy = (data['correct'] / data['total'] * 100) if data['total'] > 0 else 0
        incorrect = data['total'] - data['correct']

        if accuracy < 50 or incorrect > data['correct']:
            weak_areas.append({
                'topic': topic,
                'accuracy': round(accuracy, 1),
                'correct': data['correct'],
                'total': data['total'],
                'suggestion': f'Review materials related to {topic}'
            })

    return weak_areas


def get_overall_analytics() -> dict:
    """Get overall learning analytics."""
    attempts = QuizAttempt.query.all()

    if not attempts:
        return {
            'total_quizzes': 0,
            'average_accuracy': 0,
            'total_study_time': 0,
            'mastery_level': 1,
            'topic_mastery': {},
            'weak_topics': [],
            'performance_history': []
        }

    total_correct = sum(a.correct_answers for a in attempts)
    total_questions = sum(a.total_questions for a in attempts)
    total_time = sum(a.time_taken for a in attempts)
    avg_accuracy = (total_correct / total_questions * 100) if total_questions > 0 else 0

    # Aggregate topic performance
    all_topic_results = {}
    for attempt in attempts:
        answers = json.loads(attempt.answers) if attempt.answers else []
        for ans in answers:
            topic = ans.get('topic', 'General')
            if topic not in all_topic_results:
                all_topic_results[topic] = {'correct': 0, 'total': 0}
            all_topic_results[topic]['total'] += 1
            if ans.get('is_correct'):
                all_topic_results[topic]['correct'] += 1

    # Topic mastery percentages
    topic_mastery = {}
    for topic, data in all_topic_results.items():
        topic_mastery[topic] = round(data['correct'] / data['total'] * 100, 1) if data['total'] > 0 else 0

    # Weak topics
    weak_topics = detect_weak_areas(all_topic_results)

    # Mastery level based on average accuracy
    mastery_level = max(1, int(avg_accuracy / 2.5))

    # Performance history (last 10 attempts)
    history = [{
        'date': a.created_at.strftime('%b %d'),
        'score': a.score,
        'quiz_id': a.quiz_id
    } for a in attempts[-10:]]

    return {
        'total_quizzes': len(attempts),
        'average_accuracy': round(avg_accuracy, 1),
        'total_study_time': total_time,
        'mastery_level': mastery_level,
        'docs_analyzed': total_questions,
        'topic_mastery': topic_mastery,
        'weak_topics': weak_topics,
        'performance_history': history
    }
