from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models import Profile, Resume
from app.utils.cv_parser import extract_text_from_file
from app.services.gemini_service import parse_resume_data
import os
import json
import datetime

main_bp = Blueprint('main', __name__, template_folder='../templates/main')

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    resumes = current_user.resumes.order_by(Resume.upload_date.desc()).all()
    return render_template('dashboard.html', user=current_user, resumes=resumes)

@main_bp.route('/upload_cv', methods=['POST'])
@login_required
def upload_cv():
    if 'cv' not in request.files:
        flash('No file part')
        return redirect(request.url)
    file = request.files['cv']
    if file.filename == '':
        flash('No selected file')
        return redirect(request.url)

    if not allowed_file(file.filename):
        flash('Invalid file type. Allowed: PDF, DOCX')
        return redirect(request.url)

    if file:
        filename = secure_filename(file.filename)
        # Ensure unique filename to avoid overwrites or handle it
        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        unique_filename = f"{current_user.id}_{timestamp}_{filename}"
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)

        # Parse content
        text_content = extract_text_from_file(filepath)
        parsed_data = parse_resume_data(text_content)
        parsed_json = json.dumps(parsed_data)

        # Logic for primary resume
        is_primary = False
        if current_user.resumes.count() == 0:
            is_primary = True

        resume = Resume(
            user_id=current_user.id,
            filename=unique_filename,
            is_primary=is_primary,
            parsed_content=parsed_json
        )
        db.session.add(resume)

        # Create profile if not exists
        if not current_user.profile:
            profile = Profile(user_id=current_user.id)
            db.session.add(profile)

        # Update profile with parsed data if primary
        if is_primary:
            _update_profile_from_parsed_data(current_user.profile, parsed_data)

        db.session.commit()
        flash('CV uploaded and parsed successfully!')
        return redirect(url_for('main.dashboard'))

@main_bp.route('/profile_setup', methods=['GET', 'POST'])
@login_required
def profile_setup():
    if request.method == 'POST':
        linkedin = request.form.get('linkedin')
        profession = request.form.get('profession')
        company_type = request.form.get('company_type')

        # Handle lists
        prog_langs = request.form.getlist('programming_languages')
        spoken_langs = request.form.getlist('spoken_languages')

        if not current_user.profile:
            profile = Profile(user_id=current_user.id)
            db.session.add(profile)
        else:
            profile = current_user.profile

        profile.linkedin_url = linkedin
        profile.profession = profession
        profile.company_type = company_type

        profile.programming_languages = json.dumps(prog_langs)
        profile.spoken_languages = json.dumps(spoken_langs)

        # Legacy fields update for backward compatibility
        profile.languages = ", ".join(spoken_langs)

        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('main.dashboard'))

    # Parse JSON back to lists for template
    prog_langs = []
    spoken_langs = []
    if current_user.profile:
        if current_user.profile.programming_languages:
            try:
                prog_langs = json.loads(current_user.profile.programming_languages)
            except:
                prog_langs = []
        if current_user.profile.spoken_languages:
            try:
                spoken_langs = json.loads(current_user.profile.spoken_languages)
            except:
                spoken_langs = []

    return render_template('profile_setup.html', user=current_user, prog_langs=prog_langs, spoken_langs=spoken_langs)

@main_bp.route('/set_primary_resume/<int:resume_id>')
@login_required
def set_primary_resume(resume_id):
    resume = db.session.get(Resume, resume_id)
    if not resume or resume.user_id != current_user.id:
        flash('Invalid resume')
        return redirect(url_for('main.dashboard'))

    # Unset other primaries
    current_user.resumes.filter_by(is_primary=True).update({'is_primary': False})

    resume.is_primary = True

    # Update profile from this resume
    if resume.parsed_content:
        try:
            data = json.loads(resume.parsed_content)
            if current_user.profile:
                _update_profile_from_parsed_data(current_user.profile, data)
        except:
            pass

    db.session.commit()
    flash('Primary resume updated')
    return redirect(url_for('main.dashboard'))

@main_bp.route('/delete_resume/<int:resume_id>')
@login_required
def delete_resume(resume_id):
    resume = db.session.get(Resume, resume_id)
    if not resume or resume.user_id != current_user.id:
        flash('Invalid resume')
        return redirect(url_for('main.dashboard'))

    # Remove file
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], resume.filename)
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
        except Exception as e:
            print(f"Error deleting file {filepath}: {e}")

    db.session.delete(resume)
    db.session.commit()
    flash('Resume deleted')
    return redirect(url_for('main.dashboard'))

def _update_profile_from_parsed_data(profile, data):
    """
    Helper to update profile fields from parsed resume data.
    """
    if 'languages' in data and isinstance(data['languages'], list):
        profile.spoken_languages = json.dumps(data['languages'])
        profile.languages = ", ".join(data['languages'])

    # Can also update skills to programming languages if suitable
    if 'skills' in data and isinstance(data['skills'], list):
         profile.programming_languages = json.dumps(data['skills'])
