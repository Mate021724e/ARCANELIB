import uuid


def generate_id(prefix: str = '') -> str:
    uid = str(uuid.uuid4())
    return f'{prefix}{uid}' if prefix else uid


def generate_book_id() -> str:
    return generate_id('BOOK-')


def generate_user_id() -> str:
    return generate_id('USER-')


def generate_loan_id() -> str:
    return generate_id('LOAN-')


def generate_reservation_id() -> str:
    return generate_id('RES-')
