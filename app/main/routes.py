from flask import render_template
from flask_login import current_user, login_required

from app.main import bp
from app.models import GroupMembership


@bp.route("/")
@login_required
def index():
    memberships = GroupMembership.query.filter_by(user_id=current_user.id).all()
    groups = [membership.group for membership in memberships]
    return render_template("index.html", groups=groups)
