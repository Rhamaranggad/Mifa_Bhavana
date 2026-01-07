import random
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mifa_bhavana_secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mifa.db' 

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# --- MODELS DATABASE ---

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    full_name = db.Column(db.String(150), nullable=False) 
    phone = db.Column(db.String(20), nullable=False)      
    address = db.Column(db.Text, nullable=False)          
    role = db.Column(db.String(20), default='student') 
    bookings = db.relationship('Booking', backref='student', lazy=True)

class YogaClass(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False) 
    day = db.Column(db.String(20), nullable=False)
    time = db.Column(db.String(50), nullable=False)
    image_url = db.Column(db.String(500), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    
    # FITUR BARU: KAPASITAS KELAS (Default 15 orang)
    capacity = db.Column(db.Integer, default=15)
    
    # Relasi
    bookings = db.relationship('Booking', back_populates='yoga_class', lazy=True, cascade="all, delete-orphan")

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('yoga_class.id'), nullable=False)
    booked_at = db.Column(db.DateTime, default=datetime.utcnow)
    payment_method = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='Menunggu Pembayaran')
    payment_code = db.Column(db.String(20), nullable=True) 
    pregnancy_week = db.Column(db.Integer, nullable=True) 
    health_notes = db.Column(db.Text, nullable=True)      
    
    # PERBAIKAN: Pakai back_populates biar nyambung ke atas
    yoga_class = db.relationship('YogaClass', back_populates='bookings')

class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    video_url = db.Column(db.String(500), nullable=False)
    thumbnail_url = db.Column(db.String(500), nullable=False)
    is_premium = db.Column(db.Boolean, default=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Anda tidak memiliki akses ke halaman ini!', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# --- ROUTES ---

@app.route('/')
def home():
    # --- JEBAKAN DEBUGGING ---
    print(">>> PYTHON BACA INI GAK? CEK 123 <<<") 
    # -------------------------

    classes = YogaClass.query.order_by(YogaClass.id.desc()).all()
    
    # Tambahin print lagi buat ngecek isi datanya di terminal
    print(f">>> JUMLAH KELAS YANG DIAMBIL: {len(classes)}")
    return render_template('home.html', classes=classes)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        address = request.form.get('address')

        if User.query.filter_by(username=username).first():
            flash('Username sudah terdaftar, Bun!', 'error')
        else:
            new_user = User(
                username=username, 
                email=email, 
                password=generate_password_hash(password, method='pbkdf2:sha256'),
                full_name=full_name,
                phone=phone,
                address=address,
                role='student'
            )
            db.session.add(new_user)
            db.session.commit()
            flash('Pendaftaran Berhasil! Silakan Login.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau Password salah, Bun.', 'error')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    my_bookings = Booking.query.filter_by(user_id=current_user.id).all()
    return render_template('dashboard.html', bookings=my_bookings)

@app.route('/schedule')
def schedule():
    all_classes = YogaClass.query.all()
    schedule_dict = {}
    for cls in all_classes:
        if cls.day not in schedule_dict:
            schedule_dict[cls.day] = []
        schedule_dict[cls.day].append(cls)
    return render_template('schedule.html', schedule=schedule_dict)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        new_name = request.form.get('full_name')
        new_phone = request.form.get('phone')
        new_address = request.form.get('address')
        
        current_user.full_name = new_name
        current_user.phone = new_phone
        current_user.address = new_address
        
        db.session.commit()
        flash('Profil berhasil diperbarui!', 'success')
        return redirect(url_for('profile')) 
    return render_template('profile.html')

@app.route('/education')
def education():
    videos = Video.query.all()
    is_client = False
    
    if current_user.is_authenticated:
        booking_check = Booking.query.filter_by(user_id=current_user.id).first()
        # Admin ATAU Klien bisa akses
        if current_user.role == 'admin' or booking_check:
            is_client = True
            
    return render_template('education.html', videos=videos, is_client=is_client)

@app.route('/checkout/<int:class_id>', methods=['GET', 'POST'])
@login_required
def checkout(class_id):
    yoga_class = YogaClass.query.get_or_404(class_id)
    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        pregnancy_week = request.form.get('pregnancy_week') 
        health_notes = request.form.get('health_notes')
        
        pay_code = f"8800{random.randint(100000, 999999)}" 
        
        new_booking = Booking(
            user_id=current_user.id,
            class_id=yoga_class.id,
            payment_method=payment_method,
            status='Menunggu Pembayaran',
            pregnancy_week=pregnancy_week,
            health_notes=health_notes,
            payment_code=pay_code
        )
        db.session.add(new_booking)
        db.session.commit()
        return redirect(url_for('payment', booking_id=new_booking.id))
    return render_template('checkout.html', yoga_class=yoga_class)

@app.route('/payment/<int:booking_id>')
@login_required
def payment(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        flash('Akses ditolak!', 'error')
        return redirect(url_for('dashboard'))
    return render_template('payment.html', booking=booking)

@app.route('/confirm_payment/<int:booking_id>')
@login_required
def confirm_payment(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.status = 'Menunggu Verifikasi Admin'
    db.session.commit()
    flash('Konfirmasi terkirim! Admin akan mengecek pembayaran Bunda.', 'success')
    return redirect(url_for('dashboard'))

# --- ROUTES ADMIN PANEL (LENGKAP CRUD) ---

@app.route('/admin')
@admin_required
def admin_dashboard():
    # 1. Data Booking
    all_bookings = Booking.query.order_by(Booking.booked_at.desc()).all()
    
    # 2. Data Statistik
    total_income = sum(b.yoga_class.price for b in all_bookings if b.status == 'Lunas')
    total_booking = len(all_bookings)
    pending_booking = len([b for b in all_bookings if b.status == 'Menunggu Verifikasi Admin'])
    
    # 3. Data Konten (Kelas & Video) -> Buat di-manage
    classes = YogaClass.query.all()
    videos = Video.query.all()
    
    return render_template('admin_dashboard.html', 
                           bookings=all_bookings, 
                           classes=classes,
                           videos=videos,
                           total_income=total_income,
                           total_booking=total_booking,
                           pending_booking=pending_booking)

@app.route('/admin/approve/<int:booking_id>')
@admin_required
def admin_approve(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.status = 'Lunas'
    db.session.commit()
    flash('Booking berhasil di-ACC!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject/<int:booking_id>')
@admin_required
def admin_reject(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.status = 'Dibatalkan'
    db.session.commit()
    flash('Booking dibatalkan.', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add_class', methods=['POST'])
@admin_required
def add_class():
    name = request.form.get('name')
    category = request.form.get('category')
    day = request.form.get('day')
    time = request.form.get('time')
    
    # --- PERBAIKAN DI SINI ---
    raw_price = request.form.get('price') 
    # Hapus titik (.) dan koma (,) biar jadi angka murni
    clean_price = raw_price.replace('.', '').replace(',', '') 
    price = int(clean_price)
    # -------------------------

    image_url = request.form.get('image_url') or '/static/images/kelas1.jpg' 
    
    new_class = YogaClass(name=name, category=category, day=day, time=time, price=price, image_url=image_url)
    db.session.add(new_class)
    db.session.commit()
    flash('Kelas baru berhasil ditambahkan!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_class/<int:class_id>')
@admin_required
def delete_class(class_id):
    cls = YogaClass.query.get_or_404(class_id)
    # Hapus semua booking terkait kelas ini dulu biar gak error
    Booking.query.filter_by(class_id=class_id).delete()
    db.session.delete(cls)
    db.session.commit()
    flash('Kelas berhasil dihapus!', 'success')
    return redirect(url_for('admin_dashboard'))

# --- CRUD VIDEO ---
@app.route('/admin/add_video', methods=['POST'])
@admin_required
def add_video():
    title = request.form.get('title')
    description = request.form.get('description')
    video_url = request.form.get('video_url')
    thumbnail_url = request.form.get('thumbnail_url')
    # Cek apakah checkbox dicentang (kalau dicentang value='1')
    is_premium = True if request.form.get('is_premium') else False
    
    new_video = Video(title=title, description=description, video_url=video_url, thumbnail_url=thumbnail_url, is_premium=is_premium)
    db.session.add(new_video)
    db.session.commit()
    flash('Video baru berhasil ditambahkan!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_video/<int:video_id>')
@admin_required
def delete_video(video_id):
    video = Video.query.get_or_404(video_id)
    db.session.delete(video)
    db.session.commit()
    flash('Video berhasil dihapus!', 'success')
    return redirect(url_for('admin_dashboard'))

# --- SEED DATA ---
def seed_data():
    if YogaClass.query.count() == 0:
        classes = [
            # Tambahin capacity=...
            YogaClass(name="Prenatal Gentle Yoga", category="Trimester 1-2", day="Senin", time="16:00 WIB", price=100000, capacity=10, image_url="/static/images/kelas1.jpg"),
            YogaClass(name="Birth Ball Preparation", category="Trimester 3", day="Rabu", time="09:00 WIB", price=120000, capacity=8, image_url="/static/images/kelas2.jpg"),
            YogaClass(name="Postnatal Recovery", category="Pasca Lahir", day="Sabtu", time="08:00 WIB", price=100000, capacity=12, image_url="/static/images/kelas3.jpg"),
        ]
        db.session.bulk_save_objects(classes)
        db.session.commit()

    if Video.query.count() == 0:
        videos = [
            Video(title="15 Min Daily Yoga Flow", description="Routine yoga harian.", video_url="https://www.youtube.com/embed/yPK7ISPEu3M", thumbnail_url="https://img.youtube.com/vi/yPK7ISPEu3M/maxresdefault.jpg", is_premium=False),
            Video(title="Yoga Trimester 1 (Aman)", description="Gerakan yoga lembut.", video_url="https://www.youtube.com/embed/3VHnnpBJVsk", thumbnail_url="https://img.youtube.com/vi/3VHnnpBJVsk/maxresdefault.jpg", is_premium=False),
            Video(title="Senam Ibu Hamil Trimester 1", description="Panduan Bidan Novi.", video_url="https://www.youtube.com/embed/TQ-dbaNHxBM", thumbnail_url="https://img.youtube.com/vi/TQ-dbaNHxBM/maxresdefault.jpg", is_premium=True),
            Video(title="Senam Hamil Terlengkap Trimester 3", description="Persiapan persalinan.", video_url="https://www.youtube.com/embed/4SNn0ud0fDM", thumbnail_url="https://img.youtube.com/vi/4SNn0ud0fDM/maxresdefault.jpg", is_premium=True),
        ]
        db.session.bulk_save_objects(videos)
        db.session.commit()

    admin = User.query.filter_by(role='admin').first()
    if not admin:
        admin_user = User(
            username='admin',
            email='admin@mifa.com',
            password=generate_password_hash('admin123', method='pbkdf2:sha256'),
            full_name='Super Admin',
            phone='08123456789',
            address='Kantor Pusat Mifa Bhavana',
            role='admin'
        )
        db.session.add(admin_user)
        db.session.commit()
        print("✅ AKUN ADMIN DIBUAT")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(debug=True)