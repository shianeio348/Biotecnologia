# Imports
from flask import Blueprint, jsonify
from uuid import uuid4
import os

from flask import Flask, render_template, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from src.models import db, User
from src.forms import LoginForm, RegisterForm
import string
import random

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


# Random Generator
from src.utils.RandomGenerator import RandomGenerator


main = Blueprint('index_blueprint', __name__)


# @main.route('/')
# def index():
#     json_body = {
#         'env_variable': os.getenv('ENVIRONMENT', 'Development'),
#         'id': uuid4(),
#         'name': RandomGenerator.generate_name(),
#         'password': RandomGenerator.generate_password()
#     }

#     return jsonify(json_body)



app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Passws394kmvj2fk9wford1234@localhost/referral_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.before_request
def initialize_app():
    if not getattr(app, 'initialized', False):
    # @app.before_first_request
    # def create_tables():
        db.create_all()
        # Crear un usuario inicial con un código de referido si no existe
        if not User.query.first():
            user = User(username='initial_user', password_hash=generate_password_hash('password'))
            user.referral_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            db.session.add(user)
            db.session.commit()
        app.initialized = True  # Marcar como inicializado

@app.route('/')
def index():
    return render_template('index.html')