import os
import os
import uuid
import pandas as pd
from functools import wraps
from flask import (Flask, request, jsonify, render_template, redirect, url_for, flash, session, send_from_directory)
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from dotenv import load_dotenv

# Muat environment variables dari .env file
load_dotenv()

# Import dari file lokal
from config import Config
from models import db, bcrypt, User
from forms import LoginForm, UserForm, AdminUserEditForm
from pdf_math_converter import converter # <-- Integrasi konverter matematika baru

# Import keamanan
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Inisialisasi Aplikasi Flask
app = Flask(__name__)
app.config.from_object(Config)

# Konfigurasi folder upload & hasil (instance/uploads & instance/results)
app.config['UPLOAD_FOLDER'] = os.path.join(app.instance_path, 'uploads')
app.config['RESULT_FOLDER'] = os.path.join(app.instance_path, 'results')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULT_FOLDER'], exist_ok=True)

app.config['ALLOWED_EXTENSIONS'] = {'pdf'} # Fokus hanya pada PDF

# Inisialisasi ekstensi
db.init_app(app)
bcrypt.init_app(app)
csrf = CSRFProtect(app)
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"]
)

# Konfigurasi Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = "Harap login untuk mengakses halaman ini."
login_manager.login_message_category = "info"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# --- Helper & Dekorator ---

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash('Anda tidak memiliki izin untuk mengakses halaman ini.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# --- Rute Otentikasi & Sesi (Tidak Berubah) ---

@app.before_request
def check_concurrent_login():
    # Dikecualikan endpoint 'static'
    if current_user.is_authenticated and request.endpoint != 'static':
        if 'current_session_id' in session and current_user.current_session_id != session['current_session_id']:
            logout_user()
            flash('Anda telah login dari lokasi lain. Sesi Anda telah diakhiri.', 'info')
            return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute", error_message="Terlalu banyak percobaan login, coba lagi nanti.")
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            new_session_id = str(uuid.uuid4())
            user.current_session_id = new_session_id
            db.session.add(user)
            db.session.commit()
            session['current_session_id'] = new_session_id
            login_user(user)
            flash('Login berhasil!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Login gagal. Periksa kembali username dan password Anda.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    if current_user.is_authenticated:
        current_user.current_session_id = None
        db.session.add(current_user)
        db.session.commit()
    logout_user()
    flash('Anda telah berhasil logout.', 'success')
    return redirect(url_for('login'))

# --- Rute Aplikasi Utama ---

@app.route('/')
@login_required
def index():
    return render_template('index.html')

# --- RUTE API BARU UNTUK KONVERSI MATH PDF KE WORD ---
@app.route('/api/convert_math_pdf', methods=['POST'])
@login_required
@csrf.exempt # CSRF di-handle via header X-CSRFToken di JS
def convert_math_pdf_api():
    # Validasi input dasar
    if 'file' not in request.files:
        return jsonify({'error': 'Tidak ada file PDF yang diunggah.'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Nama file kosong.'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Format file tidak valid. Harap unggah file .pdf'}), 400

    try:
        # Simpan file PDF yang diunggah
        filename = f"{uuid.uuid4()}_{file.filename}"
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(pdf_path)

        # Siapkan output DOCX
        output_filename = filename.rsplit('.', 1)[0] + ".docx"
        output_path = os.path.join(app.config['RESULT_FOLDER'], output_filename)

        # Jalankan konversi menggunakan converter lokal
        # (Seluruh halaman: PDF -> Layout Analysis -> OCR per Blok -> DOCX via Pandoc)
        results = converter.convert(pdf_path, output_path)

        if results['success']:
            # Menyediakan link unduhan untuk file yang dihasilkan
            return jsonify({
                'success': True,
                'latex': results['latex_preview'],
                'download_url': url_for('download_result', filename=output_filename)
            })
        else:
            return jsonify({'error': results['message']}), 500

    except Exception as e:
        app.logger.error(f"Error during conversion: {e}")
        return jsonify({'error': f'Terjadi kesalahan saat memproses file: {str(e)}'}), 500

@app.route('/download/<filename>')
@login_required
def download_result(filename):
    return send_from_directory(app.config['RESULT_FOLDER'], filename, as_attachment=True)


# --- Rute Panel Admin ---
@app.route('/admin')
@admin_required
def admin_dashboard():
    users = User.query.all()
    return render_template('admin/dashboard.html', users=users)

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/add', methods=['GET', 'POST'])
@admin_required
def admin_add_user():
    form = UserForm()
    if form.validate_on_submit():
        new_user = User(username=form.username.data, is_admin=form.is_admin.data)
        new_user.set_password(form.password.data)
        db.session.add(new_user)
        db.session.commit()
        flash(f'Pengguna {new_user.username} berhasil ditambahkan!', 'success')
        return redirect(url_for('admin_users'))
    return render_template('admin/add_user.html', form=form)

@app.route('/admin/users/edit/<int:user_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_user(user_id):
    user = User.query.get_or_404(user_id)
    form = AdminUserEditForm(original_username=user.username)
    if form.validate_on_submit():
        user.username = form.username.data
        user.is_admin = form.is_admin.data
        if form.password.data:
            user.set_password(form.password.data)
        db.session.commit()
        flash(f'Pengguna {user.username} berhasil diperbarui!', 'success')
        return redirect(url_for('admin_users'))
    elif request.method == 'GET':
        form.username.data = user.username
        form.is_admin.data = user.is_admin
    return render_template('admin/edit_user.html', form=form, user=user)

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('Anda tidak bisa menghapus akun Anda sendiri!', 'danger')
        return redirect(url_for('admin_users'))
    db.session.delete(user)
    db.session.commit()
    flash(f'Pengguna {user.username} berhasil dihapus!', 'success')
    return redirect(url_for('admin_users'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
