import os
from decouple import config as decouple_config


class Config:
    SECRET_KEY = decouple_config('SECRET_KEY', 'your_secret_key')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_SECRET_KEY = decouple_config(
        'WTF_CSRF_SECRET_KEY', 'your_csrf_secret_key')

    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = decouple_config(
        'DEV_DATABASE_URL', 'mysql+pymysql://root@localhost:3306/referral_db')


class ProductionConfig(Config):
    SQLALCHEMY_DATABASE_URI = decouple_config(
        'DATABASE_URL', 'mysql+pymysql://user:password@host/db')


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
