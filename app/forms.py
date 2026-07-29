import io

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileRequired
from PIL import Image, UnidentifiedImageError
from wtforms import BooleanField, PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, URL, ValidationError

from app.models import User
from app.password_policy import password_errors

MAX_IMAGE_SIZE_BYTES = 200 * 1024
MAX_IMAGE_WIDTH = 480
MAX_IMAGE_HEIGHT = 240


def validate_password_complexity(form, field):
    errors = password_errors(field.data)
    if errors:
        raise ValidationError(" ".join(errors))


class RegistrationForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired(message="O nome não pode ser vazio.")])
    email = StringField(
        "E-mail", validators=[DataRequired(message="O e-mail é obrigatório."), Email(message="Informe um e-mail válido.")]
    )
    password = PasswordField("Senha", validators=[DataRequired(), validate_password_complexity])
    confirm_password = PasswordField(
        "Confirme a senha",
        validators=[DataRequired(), EqualTo("password", message="As senhas não coincidem.")],
    )
    submit = SubmitField("Cadastrar")

    def validate_email(self, field):
        email = field.data.strip().lower()
        if User.query.filter_by(email=email).first():
            raise ValidationError("Este e-mail já está cadastrado.")


class LoginForm(FlaskForm):
    email = StringField("E-mail", validators=[DataRequired(), Email(message="Informe um e-mail válido.")])
    password = PasswordField("Senha", validators=[DataRequired()])
    submit = SubmitField("Entrar")


class ForgotPasswordForm(FlaskForm):
    email = StringField("E-mail", validators=[DataRequired(), Email(message="Informe um e-mail válido.")])
    submit = SubmitField("Enviar link de recuperação")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("Nova senha", validators=[DataRequired(), validate_password_complexity])
    confirm_password = PasswordField(
        "Confirme a nova senha",
        validators=[DataRequired(), EqualTo("password", message="As senhas não coincidem.")],
    )
    submit = SubmitField("Redefinir senha")


class StudyGroupForm(FlaskForm):
    name = StringField(
        "Nome",
        validators=[
            DataRequired(message="O nome não pode ficar em branco."),
            Length(max=80, message="O nome deve ter no máximo 80 caracteres."),
        ],
    )
    description = TextAreaField(
        "Descrição",
        validators=[
            DataRequired(message="A descrição não pode ficar em branco."),
            Length(max=4096, message="A descrição deve ter no máximo 4096 caracteres."),
        ],
    )
    image = FileField(
        "Imagem",
        validators=[
            FileRequired(message="A imagem não pode ficar em branco."),
            FileAllowed(["png"], message="A imagem deve ser um arquivo PNG."),
        ],
    )
    submit = SubmitField("Criar grupo")

    def validate_image(self, field):
        file_storage = field.data
        if file_storage is None:
            return

        stream = file_storage.stream
        stream.seek(0, io.SEEK_END)
        size = stream.tell()
        stream.seek(0)
        if size > MAX_IMAGE_SIZE_BYTES:
            raise ValidationError(
                f"A imagem não pode ter mais de {MAX_IMAGE_SIZE_BYTES // 1024} Kb."
            )

        try:
            image = Image.open(stream)
            image.load()
        except UnidentifiedImageError as exc:
            raise ValidationError("Não foi possível ler o arquivo de imagem.") from exc

        if image.format != "PNG":
            raise ValidationError("A imagem deve ser um arquivo PNG.")

        width, height = image.size
        if width > MAX_IMAGE_WIDTH or height > MAX_IMAGE_HEIGHT:
            raise ValidationError(
                f"A imagem deve ter no máximo {MAX_IMAGE_WIDTH}x{MAX_IMAGE_HEIGHT} pixels."
            )

        stream.seek(0)


class TopicForm(FlaskForm):
    name = StringField(
        "Nome do tópico",
        validators=[
            DataRequired(message="O nome do tópico não pode ficar em branco."),
            Length(max=120, message="O nome deve ter no máximo 120 caracteres."),
        ],
    )
    color = StringField(
        "Cor",
        default="#3498db",
        validators=[
            DataRequired(message="Escolha uma cor."),
            Regexp(r"^#[0-9a-fA-F]{6}$", message="Cor inválida."),
        ],
    )
    submit = SubmitField("Criar tópico")


class RenameTopicForm(FlaskForm):
    name = StringField(
        "Nome do tópico",
        validators=[
            DataRequired(message="O nome do tópico não pode ficar em branco."),
            Length(max=120, message="O nome deve ter no máximo 120 caracteres."),
        ],
    )
    color = StringField(
        "Cor",
        default="#3498db",
        validators=[
            DataRequired(message="Escolha uma cor."),
            Regexp(r"^#[0-9a-fA-F]{6}$", message="Cor inválida."),
        ],
    )
    submit = SubmitField("Salvar")


class ItemForm(FlaskForm):
    name = StringField(
        "Nome",
        validators=[
            DataRequired(message="O nome não pode ficar em branco."),
            Length(max=80, message="O nome deve ter no máximo 80 caracteres."),
        ],
    )
    link = StringField(
        "Link",
        validators=[
            DataRequired(message="O link não pode ficar em branco."),
            URL(message="Informe uma URL válida."),
        ],
    )
    submit = SubmitField("Adicionar item")


class ShareGroupForm(FlaskForm):
    email = StringField(
        "E-mail do usuário",
        validators=[DataRequired(message="O e-mail é obrigatório."), Email(message="Informe um e-mail válido.")],
    )
    can_write = BooleanField("Permitir edição (adicionar, editar, mover e remover tópicos/itens)")
    submit = SubmitField("Compartilhar")


class EditItemForm(FlaskForm):
    name = StringField(
        "Nome",
        validators=[
            DataRequired(message="O nome não pode ficar em branco."),
            Length(max=80, message="O nome deve ter no máximo 80 caracteres."),
        ],
    )
    link = StringField(
        "Link",
        validators=[
            DataRequired(message="O link não pode ficar em branco."),
            URL(message="Informe uma URL válida."),
        ],
    )
    submit = SubmitField("Salvar")
