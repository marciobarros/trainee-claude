import secrets
from datetime import datetime, timedelta, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    reset_tokens = db.relationship(
        "PasswordResetToken", backref="user", lazy=True, cascade="all, delete-orphan"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class PasswordResetToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False, nullable=False)

    @staticmethod
    def generate_for_user(user, valid_hours=24):
        token = secrets.token_urlsafe(32)
        reset_token = PasswordResetToken(
            token=token,
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=valid_hours),
        )
        db.session.add(reset_token)
        return reset_token

    def is_valid(self):
        expires_at = self.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        return not self.used and expires_at > datetime.now(timezone.utc)


class StudyGroup(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image_filename = db.Column(db.String(255), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    owner = db.relationship("User", backref="owned_groups")
    memberships = db.relationship(
        "GroupMembership", backref="group", lazy=True, cascade="all, delete-orphan"
    )
    topics = db.relationship(
        "Topic",
        backref="group",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="Topic.position, Topic.id",
    )


class GroupMembership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey("study_group.id"), nullable=False)
    can_read = db.Column(db.Boolean, default=True, nullable=False)
    can_write = db.Column(db.Boolean, default=True, nullable=False)
    joined_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", backref="memberships")

    __table_args__ = (db.UniqueConstraint("user_id", "group_id", name="uq_user_group"),)


class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    color = db.Column(db.String(7), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey("study_group.id"), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)

    items = db.relationship(
        "Item",
        backref="topic",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="Item.position, Item.id",
    )

    __table_args__ = (db.UniqueConstraint("group_id", "name", name="uq_topic_group_name"),)


class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    link = db.Column(db.String(2048), nullable=False)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)

    seen_by = db.relationship(
        "ItemSeen", backref="item", lazy=True, cascade="all, delete-orphan"
    )
    not_interested_by = db.relationship(
        "ItemNotInterested", backref="item", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def youtube_id(self):
        from app.youtube import extract_youtube_id

        return extract_youtube_id(self.link)


class ItemSeen(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    seen_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint("user_id", "item_id", name="uq_user_item_seen"),)


class ItemNotInterested(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    marked_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint("user_id", "item_id", name="uq_user_item_not_interested"),
    )
