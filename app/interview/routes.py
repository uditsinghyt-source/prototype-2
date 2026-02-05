from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models import InterviewSession, Question, Answer
from app.services.gemini_service import generate_questions, evaluate_answer
from app.services.proctor_service import ProctorService

interview_bp = Blueprint('interview', __name__, template_folder='../templates/interview')
proctor_service = ProctorService()

@interview_bp.route('/start_interview_setup')
@login_required
def start_interview_setup():
    return render_template('interview_start.html')

@interview_bp.route('/start_interview')
@login_required
def start_interview():
    if not current_user.profile:
        flash('Please complete your profile first.')
        return redirect(url_for('main.profile_setup'))

    profession = current_user.profile.profession or "General"
    languages = current_user.profile.languages or "English"

    questions_list = generate_questions(profession, languages)

    session = InterviewSession(user_id=current_user.id, job_role=profession)
    db.session.add(session)
    db.session.commit()

    for i, q_text in enumerate(questions_list):
        question = Question(session_id=session.id, text=q_text, order=i+1)
        db.session.add(question)
    db.session.commit()

    return redirect(url_for('interview.interview_session', session_id=session.id))

@interview_bp.route('/interview/<int:session_id>')
@login_required
def interview_session(session_id):
    session = db.session.get(InterviewSession, session_id)
    if not session or session.user_id != current_user.id:
        flash('Invalid session.')
        return redirect(url_for('main.dashboard'))

    return render_template('interview.html', session=session)

@interview_bp.route('/submit_answer', methods=['POST'])
@login_required
def submit_answer():
    data = request.json
    session_id = data.get('session_id')
    question_id = data.get('question_id')
    answer_text = data.get('answer_text')

    session = db.session.get(InterviewSession, session_id)
    if not session or session.user_id != current_user.id:
        return {'error': 'Invalid session'}, 403

    question = db.session.get(Question, question_id)
    if not question:
        return {'error': 'Invalid question'}, 404

    eval_result = evaluate_answer(question.text, answer_text, session.job_role)

    answer = Answer(
        question_id=question_id,
        transcribed_text=answer_text,
        score=eval_result.get('score', 0),
        feedback=eval_result.get('feedback', '')
    )
    db.session.add(answer)
    db.session.commit()

    return {'status': 'success'}

@interview_bp.route('/proctor_frame', methods=['POST'])
@login_required
def proctor_frame():
    data = request.json
    flags = proctor_service.analyze_frame(data.get('image'))
    return {'flags': flags}

@interview_bp.route('/results/<int:session_id>')
@login_required
def results(session_id):
    session = db.session.get(InterviewSession, session_id)
    if not session or session.user_id != current_user.id:
        flash('Invalid session.')
        return redirect(url_for('main.dashboard'))

    total_score = 0
    count = 0
    for q in session.questions:
        if q.answer:
            total_score += q.answer.score
            count += 1

    avg_score = total_score / count if count > 0 else 0

    session.total_score = avg_score
    db.session.commit()

    return render_template('results.html', session=session, total_score=avg_score)
