from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models import Profile, ResumeData
from app.services import file_service, gemini_service
import os
import json

main_bp = Blueprint('main', __name__, template_folder='../templates/main')

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    resume_content = {}
    if current_user.resume_data and current_user.resume_data.content:
        try:
            resume_content = json.loads(current_user.resume_data.content)
        except:
            pass
    return render_template('dashboard.html', user=current_user, resume_content=resume_content)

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
    if file:
        filename = secure_filename(file.filename)
        filename = f"{current_user.id}_{filename}"

        if not os.path.exists(current_app.config['UPLOAD_FOLDER']):
            os.makedirs(current_app.config['UPLOAD_FOLDER'])

        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        if not current_user.profile:
            profile = Profile(user_id=current_user.id)
            db.session.add(profile)
        else:
            profile = current_user.profile

        profile.cv_filename = filename

        # Parse CV
        try:
            text = file_service.extract_text(filepath)
            parsed_data = gemini_service.parse_cv_text(text)

            if not current_user.resume_data:
                resume_data = ResumeData(user_id=current_user.id)
                db.session.add(resume_data)
            else:
                resume_data = current_user.resume_data

            resume_data.original_text = text
            resume_data.content = json.dumps(parsed_data)

            # Auto-fill profile fields if empty
            if not profile.linkedin_url and parsed_data.get('personal_info', {}).get('linkedin'):
                 profile.linkedin_url = parsed_data['personal_info']['linkedin']

            # Extract skills to profile languages field (as a comma separated string)
            if not profile.languages and parsed_data.get('skills'):
                 profile.languages = ", ".join(parsed_data['skills'])

            flash('CV uploaded and parsed successfully!')
        except Exception as e:
            print(f"Error processing CV: {e}")
            flash('CV uploaded but parsing failed.')

        db.session.commit()

        return redirect(url_for('main.dashboard'))

@main_bp.route('/profile_setup', methods=['GET', 'POST'])
@login_required
def profile_setup():
    if request.method == 'POST':
        # Simple manual form handling for now or upgrade to WTF later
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
        return redirect(url_for('main.dashboard'))

    return render_template('profile_setup.html', user=current_user)
