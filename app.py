from flask import Flask, render_template, redirect, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
db = SQLAlchemy(app)

# --- MODELS ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.Text, nullable=False)
    deadlines = db.relationship('Deadline', backref='owner', lazy=True)
    notes = db.relationship('Note', backref='owner', lazy=True)

class Deadline(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    due_date = db.Column(db.String(50), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    password = db.Column(db.Text, nullable=False) # Hashed Note Password
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# --- ROUTES ---
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        hashed_pw = generate_password_hash(request.form['password'], method='pbkdf2:sha256')
        new_user = User(username=request.form['username'], password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('dashboard'))
        flash('Username atau Password salah!')
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    user_id = session['user_id']
    deadlines = Deadline.query.filter_by(user_id=user_id).all()
    notes = Note.query.filter_by(user_id=user_id).all()
    return render_template('dashboard.html', deadlines=deadlines, notes=notes)

# --- CRUD DEADLINE ---
@app.route('/add_deadline', methods=['POST'])
def add_deadline():
    new_dl = Deadline(title=request.form['title'], due_date=request.form['due_date'], user_id=session['user_id'])
    db.session.add(new_dl)
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/delete_deadline/<int:id>')
def delete_deadline(id):
    dl = Deadline.query.get(id)
    if dl.user_id == session['user_id']:
        db.session.delete(dl)
        db.session.commit()
    return redirect(url_for('dashboard'))

# --- CRUD NOTES ---
@app.route('/add_note', methods=['POST'])
def add_note():
    hashed_note_pw = generate_password_hash(request.form['note_password'], method='pbkdf2:sha256')
    new_note = Note(
        title=request.form['title'], 
        content=request.form['content'], 
        password=hashed_note_pw, 
        user_id=session['user_id']
    )
    db.session.add(new_note)
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/view_note/<int:id>', methods=['GET', 'POST'])
def view_note(id):
    note = Note.query.get(id)
    if request.method == 'POST':
        if check_password_hash(note.password, request.form['password']):
            return render_template('view_note.html', note=note)
        flash('Password Note Salah!')
    return render_template('enter_password.html', note_id=id)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all() # Membuat tabel otomatis jika belum ada
    app.run(debug=True)