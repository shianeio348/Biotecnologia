import string
import random
import datetime
from config import config
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Optional
from werkzeug.security import generate_password_hash, check_password_hash
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'login'


def init_app(config_name='default'):
    app = Flask(__name__)
    # Load configuration from config.py
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    # Set this immediately after app creation
    app.config['SECRET_KEY'] = 'your_secret_key'
    # Add this for Flask-WTF CSRF protection
    app.config['WTF_CSRF_SECRET_KEY'] = 'your_csrf_secret_key'
    app.config['SQLALCHEMY_DATABASE_URI'] = config[config_name].SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    print("DB URI:", app.config.get("SQLALCHEMY_DATABASE_URI"))

    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        # Import models here so they are registered with SQLAlchemy
        class User(UserMixin, db.Model):
            id = db.Column(db.Integer, primary_key=True)
            username = db.Column(db.String(80), unique=True, nullable=False)
            email = db.Column(db.String(120), unique=True, nullable=False)
            password_hash = db.Column(db.String(128))
            referral_code = db.Column(db.String(20), unique=True)
            referred_by_id = db.Column(db.Integer, db.ForeignKey('user.id'))
            referred_by = db.relationship(
                'User', remote_side=[id], backref='referrals')
            date_joined = db.Column(
                db.DateTime, default=datetime.datetime.utcnow)

            def set_password(self, password):
                self.password_hash = generate_password_hash(password)

            def check_password(self, password):
                return check_password_hash(self.password_hash, password)

        @login_manager.user_loader
        def load_user(user_id):
            return User.query.get(int(user_id))

        class RegistrationForm(FlaskForm):
            username = StringField('Username', validators=[
                                   DataRequired(), Length(min=4, max=80)])
            email = StringField('Email', validators=[DataRequired(), Email()])
            password = PasswordField('Password', validators=[
                                     DataRequired(), Length(min=6)])
            referral_code = StringField(
                'Referral Code (optional)', validators=[Optional()])
            submit = SubmitField('Sign Up')

        class LoginForm(FlaskForm):
            email = StringField('Email', validators=[DataRequired(), Email()])
            password = PasswordField('Password', validators=[DataRequired()])
            submit = SubmitField('Login')

        def generate_referral_code(length=8):
            chars = string.ascii_uppercase + string.digits
            while True:
                code = ''.join(random.choices(chars, k=length))
                if not User.query.filter_by(referral_code=code).first():
                    return code

        @app.route('/')
        def index():
            return redirect(url_for('register'))

        @app.route('/register', methods=['GET', 'POST'])
        def register():
            form = RegistrationForm()
            ref_code = request.args.get('ref')
            if request.method == 'GET' and ref_code:
                form.referral_code.data = ref_code
            if form.validate_on_submit():
                username = form.username.data
                email = form.email.data
                password = form.password.data
                ref_code = form.referral_code.data

                if User.query.filter_by(username=username).first():
                    flash('Username already exists.', 'error')
                    return redirect(url_for('register'))
                if User.query.filter_by(email=email).first():
                    flash('Email already registered.', 'error')
                    return redirect(url_for('register'))

                referred_by_id = None
                if ref_code:
                    referrer = User.query.filter_by(
                        referral_code=ref_code).first()
                    if referrer:
                        referred_by_id = referrer.id

                new_user = User(
                    username=username,
                    email=email,
                    referral_code=generate_referral_code(),
                    referred_by_id=referred_by_id
                )
                new_user.set_password(password)
                db.session.add(new_user)
                try:
                    db.session.commit()
                    flash('Registration successful! You can now log in.', 'success')
                    return redirect(url_for('login', registered=1, ref=username))
                except Exception as e:
                    db.session.rollback()
                    flash('An error occurred while saving your data.', 'error')
                    return redirect(url_for('register'))
            else:
                print('Registration form errors:', form.errors)
            return render_template('register.html', form=form)

        @app.route('/register', methods=['POST'])
        def register_api():
            try:
                data = request.get_json()
                username = data.get('username')
                email = data.get('email')
                password = data.get('password')
                print(
                    f"Received registration: username={username}, email={email}")
                if not username or not password or not email:
                    print("Missing required fields")
                    return jsonify({'error': 'Username, email, and password required'}), 400
                if User.query.filter_by(username=username).first():
                    print("Username already exists")
                    return jsonify({'error': 'Username already exists'}), 400
                if User.query.filter_by(email=email).first():
                    print("Email already registered")
                    return jsonify({'error': 'Email already registered'}), 400
                # Create user
                new_user = User(username=username, email=email)
                new_user.set_password(password)
                if not new_user.referral_code:
                    new_user.referral_code = generate_referral_code()
                db.session.add(new_user)
                print('Attempting to commit new user (API):',
                      new_user.username, new_user.email)
                try:
                    db.session.commit()
                    print('User committed successfully (API):',
                          new_user.username)
                    return jsonify({'success': True, 'message': 'Registration successful! Your data has been saved.', 'url': url_for('login', _external=True)}), 201
                except Exception as e:
                    db.session.rollback()
                    print('Error committing user (API):', e)
                    return jsonify({'error': 'Internal server error'}), 500
            except Exception as e:
                print(f"Error in /register: {e}")
                return jsonify({'error': 'Internal server error'}), 500

        @app.route('/login', methods=['GET', 'POST'])
        def login():
            form = LoginForm()
            referral_link = None
            show_modal = False
            if request.method == 'GET' and request.args.get('registered') == '1' and request.args.get('ref'):
                show_modal = True
                ref_username = request.args.get('ref')
                # Look up the user by username and get their referral_code
                user = User.query.filter_by(username=ref_username).first()
                if user:
                    referral_link = f"http://localhost:5000/register?ref={user.referral_code}"
                else:
                    referral_link = None
            if form.validate_on_submit():
                user = User.query.filter_by(email=form.email.data).first()
                if user and user.check_password(form.password.data):
                    login_user(user)
                    return redirect(url_for('dashboard'))
                flash('Invalid credentials')
            if current_user.is_authenticated:
                referral_link = f"http://localhost:5000/register?ref={current_user.referral_code}"
            return render_template('login.html', form=form, current_user=current_user, referral_link=referral_link, show_modal=show_modal)

        @app.route('/dashboard')
        @login_required
        def dashboard():
            referrals = User.query.filter_by(
                referred_by_id=current_user.id).all()
            # These are the users who signed up using the current user's referral link
            signed_up_users = User.query.filter_by(
                referred_by_id=current_user.id).all()
            return render_template('dashboard.html',
                                   referrals=referrals,
                                   referral_code=current_user.referral_code,
                                   signed_up_users=signed_up_users)

        @app.route('/logout')
        @login_required
        def logout():
            logout_user()
            return redirect(url_for('index'))

        @app.route('/subscription')
        def subscription():
            return render_template('subscription.html')

        @app.route('/test-insert')
        def test_insert():
            from datetime import datetime
            try:
                test_user = User(
                    username='debuguser',
                    email='debug@example.com',
                    password_hash='debughash',
                    referral_code='DEBUG123',
                    date_joined=datetime.utcnow()
                )
                db.session.add(test_user)
                db.session.commit()
                return 'Test user inserted successfully! Check your database.', 200
            except Exception as e:
                db.session.rollback()
                return f'Error inserting test user: {e}', 500

    with app.app_context():
        # Create all database tables
        db.create_all()

    return app
