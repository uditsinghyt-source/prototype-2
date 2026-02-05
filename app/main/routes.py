from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models import Profile
import os

main_bp = Blueprint('main', __name__, template_folder='../templates/main')

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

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
        file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))

        if not current_user.profile:
            profile = Profile(user_id=current_user.id)
            db.session.add(profile)
        else:
            profile = current_user.profile

        profile.cv_filename = filename
        db.session.commit()
        flash('CV uploaded successfully!')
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
