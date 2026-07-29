import re

MIN_LENGTH = 8
UPPERCASE_RE = re.compile(r"[A-Z]")
LOWERCASE_RE = re.compile(r"[a-z]")
DIGIT_RE = re.compile(r"\d")
PUNCTUATION_RE = re.compile(r"""[!"#$%&'()*+,\-./:;<=>?@\[\]^_`{|}~\\]""")


def password_errors(password):
    """Return a list of human-readable errors for a password, empty if valid."""
    errors = []
    if len(password) < MIN_LENGTH:
        errors.append(f"A senha deve ter pelo menos {MIN_LENGTH} caracteres.")
    if not UPPERCASE_RE.search(password):
        errors.append("A senha deve conter pelo menos uma letra maiúscula.")
    if not LOWERCASE_RE.search(password):
        errors.append("A senha deve conter pelo menos uma letra minúscula.")
    if not DIGIT_RE.search(password):
        errors.append("A senha deve conter pelo menos um dígito numérico.")
    if not PUNCTUATION_RE.search(password):
        errors.append("A senha deve conter pelo menos um sinal de pontuação.")
    return errors
