import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SECRET_KEY = "supersecret"
SQLALCHEMY_DATABASE_URI = "mysql+pymysql://root:@localhost/bisnis_clothing"
SQLALCHEMY_TRACK_MODIFICATIONS = False
