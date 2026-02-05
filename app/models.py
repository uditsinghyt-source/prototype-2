from app.extensions import db, login_manager
from flask_login import UserMixin
from datetime import datetime

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True)
    email = db.Column(db.String(120), unique=True, index=True)
    password_hash = db.Column(db.String(128))

    profile = db.relationship('Profile', backref='user', uselist=False)
    resumes = db.relationship('Resume', backref='user', lazy='dynamic')
    interviews = db.relationship('InterviewSession', backref='user', lazy='dynamic')

    def __repr__(self):
        return f'<User {self.username}>'

class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True)
    linkedin_url = db.Column(db.String(256))
    languages = db.Column(db.String(256))
    profession = db.Column(db.String(128))
    company_type = db.Column(db.String(128))

    programming_languages = db.Column(db.Text)
    spoken_languages = db.Column(db.Text)

    def __repr__(self):
        return f'<Profile {self.user_id}>'

class Resume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    filename = db.Column(db.String(256))
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_primary = db.Column(db.Boolean, default=False)
    parsed_content = db.Column(db.Text)

    def __repr__(self):
        return f'<Resume {self.filename}>'

class InterviewSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    job_role = db.Column(db.String(128))
    total_score = db.Column(db.Float, default=0.0)
    feedback = db.Column(db.Text)

    questions = db.relationship('Question', backref='session', lazy='dynamic')

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('interview_session.id'))
    text = db.Column(db.Text)
    order = db.Column(db.Integer)

    answer = db.relationship('Answer', backref='question', uselist=False)

class Answer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'))
    transcribed_text = db.Column(db.Text)
    score = db.Column(db.Float)
    feedback = db.Column(db.Text)
    proctoring_flags = db.Column(db.Text) # JSON string of flags raised
