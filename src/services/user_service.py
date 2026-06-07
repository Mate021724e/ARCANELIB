from typing import List, Optional
from src.models.user import User, UserRole, UserStatus
from src.storage.interfaces import IUserRepository
from src.utils.id_generator import generate_user_id
from src.utils.exceptions import (
    UserNotFoundError, DuplicateEmailError, InsufficientPermissionsError,
)


class UserService:
    def __init__(self, user_repo: IUserRepository):
        self._repo = user_repo

    def register_reader(self, name: str, email: str) -> User:
        if self._repo.find_by_email(email):
            raise DuplicateEmailError(email)
        user = User(id=generate_user_id(), name=name, email=email, role=UserRole.READER)
        return self._repo.add(user)

    def register_librarian(self, name: str, email: str) -> User:
        if self._repo.find_by_email(email):
            raise DuplicateEmailError(email)
        user = User(id=generate_user_id(), name=name, email=email, role=UserRole.LIBRARIAN)
        return self._repo.add(user)

    def get_user(self, user_id: str) -> User:
        user = self._repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        return user

    def get_all_users(self) -> List[User]:
        return self._repo.get_all()

    def find_by_email(self, email: str) -> Optional[User]:
        return self._repo.find_by_email(email)

    def block_user(self, user_id: str, reason: str, by_librarian_id: str) -> User:
        librarian = self._repo.get_by_id(by_librarian_id)
        if not librarian or librarian.role not in (UserRole.LIBRARIAN, UserRole.ADMIN):
            raise InsufficientPermissionsError(by_librarian_id, "block_user")
        user = self.get_user(user_id)
        user.block(reason)
        return self._repo.update(user)

    def unblock_user(self, user_id: str, by_librarian_id: str) -> User:
        librarian = self._repo.get_by_id(by_librarian_id)
        if not librarian or librarian.role not in (UserRole.LIBRARIAN, UserRole.ADMIN):
            raise InsufficientPermissionsError(by_librarian_id, "unblock_user")
        user = self.get_user(user_id)
        user.unblock()
        return self._repo.update(user)

    def pay_fines(self, user_id: str, amount: float) -> float:
        user = self.get_user(user_id)
        paid = user.pay_fine(amount)
        if user.unpaid_fines == 0 and user.status == UserStatus.BLOCKED:
            if user.block_reason == 'Unpaid fines exceeded limit':
                user.unblock()
        self._repo.update(user)
        return paid

    def pay_all_fines(self, user_id: str) -> float:
        user = self.get_user(user_id)
        paid = user.pay_all_fines()
        self._repo.update(user)
        return paid

    def get_active_users(self) -> List[User]:
        return self._repo.find_active()

    def get_blocked_users(self) -> List[User]:
        return self._repo.find_blocked()

    def get_statistics(self) -> dict:
        all_users = self._repo.get_all()
        return {
            'total': len(all_users),
            'active': sum(1 for u in all_users if u.status == UserStatus.ACTIVE),
            'blocked': sum(1 for u in all_users if u.status == UserStatus.BLOCKED),
            'readers': sum(1 for u in all_users if u.role == UserRole.READER),
            'librarians': sum(1 for u in all_users if u.role == UserRole.LIBRARIAN),
        }
