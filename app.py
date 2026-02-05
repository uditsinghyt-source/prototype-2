from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from config import Config
from models import db, User, Profile, InterviewSession, Question, Answer
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from genai_utils import generate_questions, evaluate_answer
import cv2
import mediapipe as mp
import numpy as np
import base64
import json

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Create upload directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid username or password')
    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email')
        # Mock sending email
        flash(f'Password reset link sent to {email}')
        return redirect(url_for('login'))
    return render_template('forgot_password.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('signup'))

        user = User(username=username, email=email, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

@app.route('/upload_cv', methods=['POST'])
@login_required
def upload_cv():
    if 'cv' not in request.files:
        flash('No file part')
        return redirect(request.url)
    file = request.files['cv']
    if file.filename == '':
        flash('No selected file')
        return redirect(request.url)
    if file:
        filename = secure_filename(file.filename)
        # Add user id to filename to avoid collisions
        filename = f"{current_user.id}_{filename}"
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        if not current_user.profile:
            profile = Profile(user_id=current_user.id)
            db.session.add(profile)
        else:
            profile = current_user.profile

        profile.cv_filename = filename
        db.session.commit()
        flash('CV uploaded successfully!')
        return redirect(url_for('dashboard'))

@app.route('/profile_setup', methods=['GET', 'POST'])
@login_required
def profile_setup():
    if request.method == 'POST':
        linkedin = request.form.get('linkedin')
        languages = request.form.get('languages')
        profession = request.form.get('profession')
        company_type = request.form.get('company_type')

        if not current_user.profile:
            profile = Profile(user_id=current_user.id)
            db.session.add(profile)
        else:
            profile = current_user.profile

        profile.linkedin_url = linkedin
        profile.languages = languages
        profile.profession = profession
        profile.company_type = company_type

        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('dashboard'))

    return render_template('profile_setup.html', user=current_user)

@app.route('/start_interview_setup')
@login_required
def start_interview_setup():
    # Placeholder for interview start
    return render_template('interview_start.html')

@app.route('/start_interview')
@login_required
def start_interview():
    if not current_user.profile:
        flash('Please complete your profile first.')
        return redirect(url_for('profile_setup'))

    profession = current_user.profile.profession or "General"
    languages = current_user.profile.languages or "English"

    # Generate Questions
    questions_list = generate_questions(profession, languages)

    # Create Session
    session = InterviewSession(user_id=current_user.id, job_role=profession)
    db.session.add(session)
    db.session.commit()

    # Save Questions
    for i, q_text in enumerate(questions_list):
        question = Question(session_id=session.id, text=q_text, order=i+1)
        db.session.add(question)
    db.session.commit()

    return redirect(url_for('interview', session_id=session.id))

@app.route('/interview/<int:session_id>')
@login_required
def interview(session_id):
    session = db.session.get(InterviewSession, session_id)
    if not session or session.user_id != current_user.id:
        flash('Invalid session.')
        return redirect(url_for('dashboard'))

    return render_template('interview.html', session=session)

@app.route('/submit_answer', methods=['POST'])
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

    # Evaluate Answer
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

# Initialize MediaPipe (Safe Fallback)
try:
    mp_face_detection = mp.solutions.face_detection
    mp_face_mesh = mp.solutions.face_mesh
    face_detection = mp_face_detection.FaceDetection(min_detection_confidence=0.5)
    face_mesh = mp_face_mesh.FaceMesh(min_detection_confidence=0.5, min_tracking_confidence=0.5)
    MEDIAPIPE_AVAILABLE = True
except Exception as e:
    print(f"MediaPipe initialization failed: {e}")
    MEDIAPIPE_AVAILABLE = False

@app.route('/proctor_frame', methods=['POST'])
@login_required
def proctor_frame():
    if not MEDIAPIPE_AVAILABLE:
        return {'flags': []}

    data = request.json
    image_data = data.get('image')

    if not image_data:
        return {'flags': []}

    # Decode image
    try:
        header, encoded = image_data.split(",", 1)
        nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception as e:
        print(f"Error decoding image: {e}")
        return {'flags': []}

    flags = []

    try:
        # 1. Face Detection (Count faces)
        results_detection = face_detection.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        if results_detection.detections:
            face_count = len(results_detection.detections)
            if face_count > 1:
                flags.append("Multiple people detected")
        else:
            flags.append("No face detected")

        # 2. Gaze/Pose Detection (Simplified)
        # If face is detected, check mesh
        if results_detection.detections:
            results_mesh = face_mesh.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            if results_mesh.multi_face_landmarks:
                for face_landmarks in results_mesh.multi_face_landmarks:
                    # Simple check: Look at nose tip (landmark 1) vs ear coords to detect turning head
                    # This is a very rough approximation.
                    h, w, c = img.shape
                    nose_tip = face_landmarks.landmark[1]
                    nose_x = nose_tip.x * w

                    # Check if nose is too far left or right (looking away)
                    # Center is w/2.
                    if nose_x < w * 0.2 or nose_x > w * 0.8:
                       flags.append("Looking away from screen")
    except Exception as e:
        print(f"Error in proctoring: {e}")

    return {'flags': flags}

@app.route('/results/<int:session_id>')
@login_required
def results(session_id):
    session = db.session.get(InterviewSession, session_id)
    if not session or session.user_id != current_user.id:
        flash('Invalid session.')
        return redirect(url_for('dashboard'))

    # Calculate total score
    total_score = 0
    count = 0
    for q in session.questions:
        if q.answer:
            total_score += q.answer.score
            count += 1

    avg_score = total_score / count if count > 0 else 0

    # Update session score
    session.total_score = avg_score
    db.session.commit()

    return render_template('results.html', session=session, total_score=avg_score)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
