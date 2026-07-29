import os
import uuid

from flask import abort, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import EditItemForm, ItemForm, RenameTopicForm, ShareGroupForm, StudyGroupForm, TopicForm
from app.groups import bp
from app.models import GroupMembership, Item, ItemNotInterested, ItemSeen, StudyGroup, Topic, User

UPLOAD_SUBDIR = os.path.join("uploads", "groups")


def next_item_position(topic_id):
    max_position = (
        db.session.query(db.func.max(Item.position)).filter_by(topic_id=topic_id).scalar()
    )
    return 0 if max_position is None else max_position + 1


def get_seen_item_ids(group, user_id):
    rows = (
        db.session.query(ItemSeen.item_id)
        .join(Item, ItemSeen.item_id == Item.id)
        .join(Topic, Item.topic_id == Topic.id)
        .filter(Topic.group_id == group.id, ItemSeen.user_id == user_id)
        .all()
    )
    return {row[0] for row in rows}


def get_not_interested_item_ids(group, user_id):
    rows = (
        db.session.query(ItemNotInterested.item_id)
        .join(Item, ItemNotInterested.item_id == Item.id)
        .join(Topic, Item.topic_id == Topic.id)
        .filter(Topic.group_id == group.id, ItemNotInterested.user_id == user_id)
        .all()
    )
    return {row[0] for row in rows}


def get_group_and_membership(group_id, require_write=False):
    group = StudyGroup.query.get_or_404(group_id)
    membership = GroupMembership.query.filter_by(
        user_id=current_user.id, group_id=group.id
    ).first()
    if membership is None:
        abort(403)
    if require_write and not membership.can_write:
        abort(403)
    return group, membership


@bp.route("/novo", methods=["GET", "POST"])
@login_required
def create():
    form = StudyGroupForm()
    if form.validate_on_submit():
        upload_dir = os.path.join(current_app.static_folder, UPLOAD_SUBDIR)
        os.makedirs(upload_dir, exist_ok=True)

        filename = f"{uuid.uuid4().hex}.png"
        form.image.data.save(os.path.join(upload_dir, filename))

        group = StudyGroup(
            name=form.name.data.strip(),
            description=form.description.data.strip(),
            image_filename=f"{UPLOAD_SUBDIR}/{filename}".replace(os.sep, "/"),
            owner_id=current_user.id,
        )
        db.session.add(group)
        db.session.flush()

        membership = GroupMembership(
            user_id=current_user.id, group_id=group.id, can_read=True, can_write=True
        )
        db.session.add(membership)
        db.session.commit()

        flash("Grupo de estudos criado com sucesso!", "success")
        return redirect(url_for("main.index"))

    return render_template("groups/create.html", form=form)


def render_group_page(
    group,
    membership,
    topic_form=None,
    rename_forms=None,
    item_forms=None,
    edit_item_forms=None,
    share_form=None,
    open_modal=None,
):
    topic_form = topic_form or TopicForm()
    share_form = share_form or ShareGroupForm()
    rename_forms = rename_forms or {
        topic.id: RenameTopicForm(name=topic.name, color=topic.color, prefix=f"rename-{topic.id}")
        for topic in group.topics
    }
    item_forms = item_forms or {
        topic.id: ItemForm(prefix=f"item-{topic.id}") for topic in group.topics
    }
    edit_item_forms = edit_item_forms or {
        item.id: EditItemForm(name=item.name, link=item.link, prefix=f"edit-item-{item.id}")
        for topic in group.topics
        for item in topic.items
    }
    return render_template(
        "groups/view.html",
        group=group,
        membership=membership,
        topic_form=topic_form,
        rename_forms=rename_forms,
        item_forms=item_forms,
        edit_item_forms=edit_item_forms,
        share_form=share_form,
        open_modal=open_modal,
        seen_item_ids=get_seen_item_ids(group, current_user.id),
        not_interested_item_ids=get_not_interested_item_ids(group, current_user.id),
        show_uninterested=session.get("show_uninterested", False),
        show_seen=session.get("show_seen", True),
        shares=[m for m in group.memberships if m.user_id != group.owner_id],
    )


@bp.route("/<int:group_id>")
@login_required
def view(group_id):
    group, membership = get_group_and_membership(group_id)
    return render_group_page(group, membership)


@bp.route("/<int:group_id>/compartilhar", methods=["POST"])
@login_required
def share_group(group_id):
    group, membership = get_group_and_membership(group_id)
    if group.owner_id != current_user.id:
        abort(403)

    form = ShareGroupForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        target_user = User.query.filter_by(email=email).first()
        if target_user is None:
            form.email.errors.append("Não existe usuário cadastrado com este e-mail.")
        elif target_user.id == current_user.id:
            form.email.errors.append("Você já é o dono deste grupo.")
        else:
            existing = GroupMembership.query.filter_by(
                user_id=target_user.id, group_id=group.id
            ).first()
            if existing:
                existing.can_write = form.can_write.data
            else:
                db.session.add(
                    GroupMembership(
                        user_id=target_user.id,
                        group_id=group.id,
                        can_read=True,
                        can_write=form.can_write.data,
                    )
                )
            db.session.commit()
            flash("Painel compartilhado com sucesso!", "success")
            return redirect(url_for("groups.view", group_id=group.id))

    return render_group_page(group, membership, share_form=form, open_modal="share-group-modal")


@bp.route("/<int:group_id>/compartilhamentos/<int:user_id>/revogar", methods=["POST"])
@login_required
def revoke_share(group_id, user_id):
    group, _ = get_group_and_membership(group_id)
    if group.owner_id != current_user.id:
        abort(403)

    membership = GroupMembership.query.filter_by(user_id=user_id, group_id=group.id).first_or_404()
    db.session.delete(membership)
    db.session.commit()
    flash("Compartilhamento cancelado.", "success")
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/rejeitar-compartilhamento", methods=["POST"])
@login_required
def reject_share(group_id):
    group, membership = get_group_and_membership(group_id)
    if group.owner_id == current_user.id:
        abort(403)
    db.session.delete(membership)
    db.session.commit()
    flash("Você saiu do painel compartilhado.", "success")
    return redirect(url_for("main.index"))


@bp.route("/<int:group_id>/topicos", methods=["POST"])
@login_required
def create_topic(group_id):
    group, membership = get_group_and_membership(group_id, require_write=True)
    form = TopicForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        exists = Topic.query.filter_by(group_id=group.id, name=name).first()
        if exists:
            form.name.errors.append("Já existe um tópico com esse nome neste grupo.")
        else:
            topic = Topic(
                name=name,
                color=form.color.data,
                group_id=group.id,
                position=len(group.topics),
            )
            db.session.add(topic)
            db.session.commit()
            flash("Tópico criado com sucesso!", "success")
            return redirect(url_for("groups.view", group_id=group.id))

    return render_group_page(group, membership, topic_form=form, open_modal="new-topic-modal")


@bp.route("/<int:group_id>/topicos/<int:topic_id>/renomear", methods=["POST"])
@login_required
def rename_topic(group_id, topic_id):
    group, membership = get_group_and_membership(group_id, require_write=True)
    topic = Topic.query.filter_by(id=topic_id, group_id=group.id).first_or_404()
    form = RenameTopicForm(prefix=f"rename-{topic.id}")
    if form.validate_on_submit():
        name = form.name.data.strip()
        exists = Topic.query.filter(
            Topic.group_id == group.id, Topic.name == name, Topic.id != topic.id
        ).first()
        if exists:
            form.name.errors.append("Já existe um tópico com esse nome neste grupo.")
        else:
            topic.name = name
            topic.color = form.color.data
            db.session.commit()
            flash("Tópico atualizado com sucesso!", "success")
            return redirect(url_for("groups.view", group_id=group.id))

    rename_forms = {
        t.id: RenameTopicForm(name=t.name, color=t.color, prefix=f"rename-{t.id}")
        for t in group.topics
    }
    rename_forms[topic.id] = form
    return render_group_page(
        group, membership, rename_forms=rename_forms, open_modal=f"rename-topic-{topic.id}"
    )


@bp.route("/<int:group_id>/topicos/<int:topic_id>/remover", methods=["POST"])
@login_required
def delete_topic(group_id, topic_id):
    group, _ = get_group_and_membership(group_id, require_write=True)
    topic = Topic.query.filter_by(id=topic_id, group_id=group.id).first_or_404()
    db.session.delete(topic)
    db.session.commit()
    flash("Tópico removido.", "success")
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/topicos/<int:topic_id>/itens", methods=["POST"])
@login_required
def create_item(group_id, topic_id):
    group, membership = get_group_and_membership(group_id, require_write=True)
    topic = Topic.query.filter_by(id=topic_id, group_id=group.id).first_or_404()
    form = ItemForm(prefix=f"item-{topic.id}")
    if form.validate_on_submit():
        item = Item(
            name=form.name.data.strip(),
            link=form.link.data.strip(),
            topic_id=topic.id,
            position=next_item_position(topic.id),
        )
        db.session.add(item)
        db.session.commit()
        flash("Item adicionado.", "success")
        return redirect(url_for("groups.view", group_id=group.id))

    item_forms = {t.id: ItemForm(prefix=f"item-{t.id}") for t in group.topics}
    item_forms[topic.id] = form
    return render_group_page(
        group, membership, item_forms=item_forms, open_modal=f"add-item-{topic.id}"
    )


@bp.route("/<int:group_id>/itens/<int:item_id>/mover", methods=["POST"])
@login_required
def move_item(group_id, item_id):
    group, _ = get_group_and_membership(group_id, require_write=True)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    direction = request.form.get("direction")

    siblings = Item.query.filter_by(topic_id=item.topic_id).order_by(Item.position, Item.id).all()
    index = siblings.index(item)

    if direction == "up" and index > 0:
        other = siblings[index - 1]
        item.position, other.position = other.position, item.position
        db.session.commit()
    elif direction == "down" and index < len(siblings) - 1:
        other = siblings[index + 1]
        item.position, other.position = other.position, item.position
        db.session.commit()

    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/itens/<int:item_id>/mover-topico", methods=["POST"])
@login_required
def move_item_to_topic(group_id, item_id):
    group, _ = get_group_and_membership(group_id, require_write=True)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    target_topic_id = request.form.get("topic_id", type=int)
    target_topic = Topic.query.filter_by(id=target_topic_id, group_id=group.id).first()
    if target_topic is None:
        flash("Tópico de destino inválido.", "error")
    else:
        item.topic_id = target_topic.id
        item.position = next_item_position(target_topic.id)
        db.session.commit()
        flash("Item movido de tópico.", "success")
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/itens/<int:item_id>/editar", methods=["POST"])
@login_required
def edit_item(group_id, item_id):
    group, membership = get_group_and_membership(group_id, require_write=True)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    form = EditItemForm(prefix=f"edit-item-{item.id}")
    if form.validate_on_submit():
        item.name = form.name.data.strip()
        item.link = form.link.data.strip()
        db.session.commit()
        flash("Item atualizado.", "success")
        return redirect(url_for("groups.view", group_id=group.id))

    edit_item_forms = {
        i.id: EditItemForm(name=i.name, link=i.link, prefix=f"edit-item-{i.id}")
        for topic in group.topics
        for i in topic.items
    }
    edit_item_forms[item.id] = form
    return render_group_page(
        group, membership, edit_item_forms=edit_item_forms, open_modal=f"edit-item-{item.id}"
    )


@bp.route("/<int:group_id>/itens/<int:item_id>/remover", methods=["POST"])
@login_required
def delete_item(group_id, item_id):
    group, _ = get_group_and_membership(group_id, require_write=True)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    db.session.delete(item)
    db.session.commit()
    flash("Item removido.", "success")
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/itens/<int:item_id>/marcar-visto", methods=["POST"])
@login_required
def mark_item_seen(group_id, item_id):
    group, _ = get_group_and_membership(group_id)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    already_seen = ItemSeen.query.filter_by(user_id=current_user.id, item_id=item.id).first()
    if already_seen is None:
        db.session.add(ItemSeen(user_id=current_user.id, item_id=item.id))
        db.session.commit()
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/itens/<int:item_id>/marcar-nao-visto", methods=["POST"])
@login_required
def mark_item_unseen(group_id, item_id):
    group, _ = get_group_and_membership(group_id)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    ItemSeen.query.filter_by(user_id=current_user.id, item_id=item.id).delete()
    db.session.commit()
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/itens/<int:item_id>/marcar-sem-interesse", methods=["POST"])
@login_required
def mark_item_not_interested(group_id, item_id):
    group, _ = get_group_and_membership(group_id)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    already_marked = ItemNotInterested.query.filter_by(
        user_id=current_user.id, item_id=item.id
    ).first()
    if already_marked is None:
        db.session.add(ItemNotInterested(user_id=current_user.id, item_id=item.id))
        db.session.commit()
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/itens/<int:item_id>/marcar-interesse", methods=["POST"])
@login_required
def mark_item_interested(group_id, item_id):
    group, _ = get_group_and_membership(group_id)
    item = (
        Item.query.join(Topic)
        .filter(Item.id == item_id, Topic.group_id == group.id)
        .first_or_404()
    )
    ItemNotInterested.query.filter_by(user_id=current_user.id, item_id=item.id).delete()
    db.session.commit()
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/preferencias/mostrar-sem-interesse", methods=["POST"])
@login_required
def set_show_uninterested(group_id):
    group, _ = get_group_and_membership(group_id)
    session["show_uninterested"] = request.form.get("show_uninterested") == "on"
    return redirect(url_for("groups.view", group_id=group.id))


@bp.route("/<int:group_id>/preferencias/mostrar-vistos", methods=["POST"])
@login_required
def set_show_seen(group_id):
    group, _ = get_group_and_membership(group_id)
    session["show_seen"] = request.form.get("show_seen") == "on"
    return redirect(url_for("groups.view", group_id=group.id))
