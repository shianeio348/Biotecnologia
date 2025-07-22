# Imports
import utils.http_session
import utils.transport
import utils.session
from src import init_app
import os

# Set the configuration name
config_name = os.getenv('FLASK_CONFIG') or 'default'
app = init_app(config_name)

if __name__ == '__main__':
    app.run(use_reloader=False)
