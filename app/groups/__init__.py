from flask import Blueprint

bp = Blueprint("groups", __name__, url_prefix="/grupos")

from app.groups import routes  # noqa: E402,F401
