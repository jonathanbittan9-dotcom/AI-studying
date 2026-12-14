import logging
import os
import sys

log = logging.getLogger(__name__)
class loading_context_settings:
    def __init__(self , model , db_url):
        self.model = model
        self.db_url = db_url

def load_settings():
    model = os.environ.get("model")
    database_url = os.environ.get("database_url")
    if not database_url:
        log.exception("[boot] COULD NOT FOUND THE DB URL")
        sys.exit(1)
    return loading_context_settings(
        model = model ,
        db_url = database_url ,
    )

