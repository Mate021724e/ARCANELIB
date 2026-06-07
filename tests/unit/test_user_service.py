import pytest
from src.services.user_service import UserService
from src.storage.in_memory import InMemoryUserRepository
from src.models.user import UserRole, UserStatus
from src.utils.exceptions import (
    UserNotFoundError, DuplicateEmailError, InsufficientPermissionsError
)


@pytest.fixture
def repo():
    return InMemoryUserRepository()

@pytest.fixture
def service(repo):
    return UserService(repo)

@pytest.fixture
def librarian(service):
    return service.register_librarian('Lib', 'lib@test.com')


class TestRegisterUser:
    def test_register_reader(self, service):
        u = service.register_reader('Alice', 'alice@test.com')
        assert u.role == UserRole.READER

    def test_register_librarian(self, service):
        u = service.register_librarian('Bob', 'bob@test.com')
        assert u.role == UserRole.LIBRARIAN

    def test_duplicate_email_raises(self, service):
        service.register_reader('Alice', 'dup@test.com')
        with pytest.raises(DuplicateEmailError):
            service.register_reader('Alice2', 'dup@test.com')

    def test_generated_id(self, service):
        u = service.register_reader('Alice', 'a@t.com')
        assert u.id is not None and len(u.id) > 0


class TestGetUser:
    def test_get_existing(self, service):
        u = service.register_reader('Alice', 'a@t.com')
        assert service.get_user(u.id) == u

    def test_get_missing_raises(self, service):
        with pytest.raises(UserNotFoundError):
            service.get_user('MISSING')


class TestBlockUser:
    def test_block_by_librarian(self, service, librarian):
        reader = service.register_reader('Alice', 'a@t.com')
        blocked = service.block_user(reader.id, 'overdue', librarian.id)
        assert blocked.status == UserStatus.BLOCKED

    def test_block_by_reader_raises(self, service):
        r1 = service.register_reader('Alice', 'a@t.com')
        r2 = service.register_reader('Bob', 'b@t.com')
        with pytest.raises(InsufficientPermissionsError):
            service.block_user(r1.id, 'test', r2.id)

    def test_unblock_by_librarian(self, service, librarian):
        reader = service.register_reader('Alice', 'a@t.com')
        service.block_user(reader.id, 'test', librarian.id)
        unblocked = service.unblock_user(reader.id, librarian.id)
        assert unblocked.status == UserStatus.ACTIVE


class TestFines:
    def test_pay_fine(self, service):
        u = service.register_reader('Alice', 'a@t.com')
        u.add_fine(10.0)
        service._repo.update(u)
        paid = service.pay_fines(u.id, 5.0)
        assert paid == 5.0

    def test_pay_all_fines(self, service):
        u = service.register_reader('Alice', 'a@t.com')
        u.add_fine(15.0)
        service._repo.update(u)
        paid = service.pay_all_fines(u.id)
        assert paid == 15.0

    def test_statistics(self, service, librarian):
        service.register_reader('Alice', 'a@t.com')
        stats = service.get_statistics()
        assert stats['total'] == 2
        assert stats['librarians'] == 1
        assert stats['readers'] == 1


class TestUserServiceEdgeCases:
    def test_register_librarian_duplicate_email_raises(self, service):
        service.register_librarian('Lib1', 'lib@test.com')
        with pytest.raises(DuplicateEmailError):
            service.register_librarian('Lib2', 'lib@test.com')

    def test_get_all_users(self, service):
        service.register_reader('A', 'a@test.com')
        service.register_reader('B', 'b@test.com')
        assert len(service.get_all_users()) == 2

    def test_find_by_email_returns_none_when_missing(self, service):
        assert service.find_by_email('noone@test.com') is None

    def test_unblock_user_no_permissions_raises(self, service):
        u = service.register_reader('U', 'u@test.com')
        reader = service.register_reader('R', 'r@test.com')
        with pytest.raises(InsufficientPermissionsError):
            service.unblock_user(u.id, reader.id)

    def test_pay_fines_auto_unblocks_user(self, service, librarian):
        from src.models.user import UserStatus
        user = service.register_reader('Debtor', 'd@test.com')
        user.unpaid_fines = 55.0
        user.block('Unpaid fines exceeded limit')
        service._repo.update(user)
        service.pay_fines(user.id, 55.0)
        updated = service.get_user(user.id)
        assert updated.status == UserStatus.ACTIVE

    def test_get_active_users(self, service):
        service.register_reader('Active', 'active@test.com')
        assert len(service.get_active_users()) >= 1

    def test_get_blocked_users(self, service, librarian):
        user = service.register_reader('ToBlock', 'block@test.com')
        service.block_user(user.id, 'test reason', librarian.id)
        blocked = service.get_blocked_users()
        assert any(u.id == user.id for u in blocked)
