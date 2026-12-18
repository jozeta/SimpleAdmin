# User and group accounts: records, input validation and the current-user rule.
import os
import pwd
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

ADMIN_GROUPS: Dict[str, Tuple[str, ...]] = {
    "linux": ("sudo", "wheel", "admin"),
    "darwin": ("admin",),
}
_NAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
_FULL_NAME_MAX = 64
_PASSWORD_MAX = 256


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

    def to_json(self) -> dict:
        return {
            "name": self.name, "id": self.id, "members": list(self.members),
            "admin": self.admin, "system": self.system,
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
    if ":" in s or "," in s or any(ord(c) < 32 or ord(c) == 127 for c in s):
        raise AccountError(
            400, "bad_request", "The full name must not contain control characters, : or ,.")
    return s


def validate_password(s) -> str:
    if not isinstance(s, str) or not 1 <= len(s) <= _PASSWORD_MAX:
        raise AccountError(400, "bad_request", "The password must be 1 to 256 characters.")
    if "\n" in s or "\r" in s or "\x00" in s:
        raise AccountError(
            400, "bad_request", "The password must not contain a line break or a NUL character.")
    return s


def current_user_names() -> Set[str]:
    """The effective user and, under sudo, the user who ran sudo."""
    names = {pwd.getpwuid(os.geteuid()).pw_name}
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user:
        names.add(sudo_user)
    return names
