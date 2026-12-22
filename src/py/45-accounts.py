# User and group accounts: records, input validation and the current-user rule.
import os
import pwd
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

ADMIN_GROUPS: Dict[str, Tuple[str, ...]] = {
    "linux": ("sudo", "wheel", "admin"),
    "darwin": ("admin",),
}
_NAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
_FULL_NAME_MAX = 64
_LINE_SEPARATORS = "\x85\u2028\u2029"  # Unicode line breaks: str.splitlines() splits at them
_PASSWORD_MAX = 256
_PASSWORD_MAX_BYTES = 512  # the terminal line buffer holds 1024; stay well inside it


class AccountError(Exception):
    """A refused account action, with the HTTP status and error code to answer with."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


@dataclass
class User:
    name: str
    full_name: str
    id: int
    groups: List[str]
    locked: Optional[bool]
    admin: bool
    system: bool
    current: bool

    def to_json(self) -> dict:
        return {
            "name": self.name, "full_name": self.full_name, "id": self.id,
            "groups": list(self.groups), "locked": self.locked, "admin": self.admin,
            "system": self.system, "current": self.current,
        }


@dataclass
class Group:
    name: str
    id: int
    members: List[str]
    admin: bool
    system: bool
    primary: List[str] = field(default_factory=list)  # users whose primary group this is

    def to_json(self) -> dict:
        return {
            "name": self.name, "id": self.id, "members": list(self.members),
            "admin": self.admin, "system": self.system, "primary": list(self.primary),
        }


def validate_name(s) -> str:
    if not isinstance(s, str) or not _NAME_RE.fullmatch(s):
        raise AccountError(
            400, "bad_request",
            "The user name must start with a lowercase letter or _, then use only lowercase "
            "letters, digits, _ and -, at most 32 characters.")
    return s


def validate_full_name(s) -> str:
    if not isinstance(s, str) or len(s) > _FULL_NAME_MAX:
        raise AccountError(400, "bad_request", "The full name must be at most 64 characters.")
    if ":" in s or "," in s or any(ord(c) < 32 or ord(c) == 127 or c in _LINE_SEPARATORS
                                   for c in s):
        raise AccountError(
            400, "bad_request", "The full name must not contain control characters, : or ,.")
    if s.startswith("-"):  # a system tool would read it as an option
        raise AccountError(400, "bad_request", "The full name must not start with -.")
    return s


def validate_password(s) -> str:
    if not isinstance(s, str) or not 1 <= len(s) <= _PASSWORD_MAX:
        raise AccountError(400, "bad_request", "The password must be 1 to 256 characters.")
    if any(ord(c) < 32 or ord(c) == 127 for c in s):
        raise AccountError(
            400, "bad_request", "The password must not contain control characters.")
    if len(s.encode("utf-8")) > _PASSWORD_MAX_BYTES:
        raise AccountError(400, "bad_request", "The password must be at most 512 bytes.")
    return s


def current_user_names() -> Set[str]:
    """The effective user and, under sudo, the user who ran sudo.

    A UID with no passwd entry (common in containers) has no name to protect; it is left out.
    """
    names: Set[str] = set()
    try:
        names.add(pwd.getpwuid(os.geteuid()).pw_name)
    except KeyError:
        pass
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user:
        names.add(sudo_user)
    return names


class Accounts:
    """Safeguards and roll-back in front of a per-OS account backend."""

    def __init__(self, backend, platform: str = sys.platform,
                 current: Optional[Set[str]] = None):
        self.backend = backend
        self.admin_groups = ADMIN_GROUPS["darwin" if platform == "darwin" else "linux"]
        self.current = set(current) if current is not None else current_user_names()

    def filevault_on(self) -> bool:
        return self.backend.filevault_on()

    def snapshot(self) -> dict:
        users = self.backend.list_users()
        for u in users:
            u.current = u.name in self.current
        return {"users": [u.to_json() for u in users],
                "groups": [g.to_json() for g in self.backend.list_groups()]}

    # -- helpers ---------------------------------------------------------
    def _user(self, name):
        validate_name(name)
        for u in self.backend.list_users():
            if u.name == name:
                return u
        raise AccountError(404, "no_such_user", "There is no user with that name.")

    def _groups(self, names) -> List[str]:
        if not isinstance(names, (list, tuple)):
            raise AccountError(400, "bad_request", "The groups must be a list.")
        known = {g.name for g in self.backend.list_groups()}
        for g in names:
            if not isinstance(g, str) or g not in known:
                raise AccountError(400, "bad_request", "That group does not exist.")
        return list(names)

    def _last_admin(self, name, group: Optional[str] = None) -> bool:
        """True if taking `name` out of the admin groups (or just `group`) leaves one empty."""
        users = {u.name: u for u in self.backend.list_users()}

        def enabled(g):
            return {m for m in [*g.members, *g.primary] if m != "root"
                    and m in users and users[m].locked is not True}

        for g in self.backend.list_groups():
            if g.name not in self.admin_groups or (group is not None and g.name != group):
                continue
            now = enabled(g)
            if name in now and len(now) == 1:
                return True
        return False

    def _guard_current(self, name):
        if name in self.current:
            raise AccountError(409, "is_current_user",
                               "You cannot lock or delete the account SimpleAdmin runs as, "
                               "or the account that started it with sudo.")

    def _guard_last_admin(self, name, group=None):
        if self._last_admin(name, group):
            raise AccountError(409, "last_admin",
                               "That would leave the computer without an enabled administrator.")

    # -- actions ---------------------------------------------------------
    def create(self, name, full_name, password, groups):
        validate_name(name)
        validate_full_name(full_name)
        validate_password(password)
        groups = self._groups(groups)
        if any(u.name == name for u in self.backend.list_users()) or \
                any(g.name == name for g in self.backend.list_groups()):
            raise AccountError(409, "exists", "A user or group with that name already exists.")
        # A failed create_user never rolls back: the name may belong to someone else, and a
        # partial create is the backend's own job to clean up.
        made_home = self.backend.create_user(name, full_name, password) is True
        try:
            for g in groups:
                self.backend.add_to_group(name, g)
        except AccountError:
            try:
                # remove the home only when this create made it: one kept from an earlier
                # delete (or any doubt) stays
                self.backend.delete_user(name, keep_home=not made_home)
            except AccountError:
                pass
            raise

    def change_groups(self, name, add, remove):
        validate_name(name)
        for lst in (add, remove):
            if not isinstance(lst, (list, tuple)):
                raise AccountError(400, "bad_request", "The groups must be a list.")
        self._user(name)
        add, remove = self._groups(add), self._groups(remove)
        primary = {g.name: g.primary for g in self.backend.list_groups()}
        # Every check runs before the first write, so a refusal leaves nothing half done.
        for g in remove:
            if name in primary.get(g, []):
                raise AccountError(
                    400, "bad_request",
                    "%s is %s's primary group and can't be removed." % (g, name))
            self._guard_last_admin(name, g)
        for g in add:
            self.backend.add_to_group(name, g)
        for g in remove:
            self.backend.remove_from_group(name, g)

    def reset_password(self, name, password):
        validate_name(name)
        validate_password(password)
        self._user(name)
        if self.backend.has_secure_token(name):
            raise AccountError(
                409, "has_secure_token",
                "This account can unlock FileVault, so its password cannot be reset here.")
        self.backend.set_password(name, password)

    def set_locked(self, name, locked, end_sessions) -> dict:
        """Lock or unlock. Returns {"sessions_ended": bool} and, for an unlock that worked
        only in part, "warning". A lock that worked stays a success even when its open
        sessions could not be ended afterwards."""
        self._user(name)
        if not locked:
            warning = self.backend.unlock(name)
            result = {"sessions_ended": False}
            if warning:
                result["warning"] = warning
            return result
        self._guard_current(name)
        self._guard_last_admin(name)
        self.backend.lock(name)
        if not end_sessions:
            return {"sessions_ended": False}
        try:
            self.backend.end_sessions(name)
        except AccountError:
            return {"sessions_ended": False}
        return {"sessions_ended": True}

    def delete(self, name, keep_home):
        self._user(name)
        self._guard_current(name)
        self._guard_last_admin(name)
        self.backend.delete_user(name, bool(keep_home))
