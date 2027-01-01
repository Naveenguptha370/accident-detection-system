"""Role definitions and RBAC permission helpers."""

from __future__ import annotations

from enum import Enum
from typing import FrozenSet


class UserRole(str, Enum):
    """Authorized system user roles."""

    ADMIN = "administrator"
    RESPONDER = "emergency_responder"
    TRAFFIC_POLICE = "traffic_police"
    OPERATOR = "monitoring_operator"


INCIDENT_READ_ROLES: FrozenSet[UserRole] = frozenset(
    {UserRole.ADMIN, UserRole.RESPONDER, UserRole.TRAFFIC_POLICE, UserRole.OPERATOR}
)

INCIDENT_VERIFY_ROLES: FrozenSet[UserRole] = frozenset(
    {UserRole.ADMIN, UserRole.TRAFFIC_POLICE, UserRole.OPERATOR}
)

INCIDENT_ASSIGN_ROLES: FrozenSet[UserRole] = frozenset(
    {UserRole.ADMIN, UserRole.TRAFFIC_POLICE}
)

CAMERA_MANAGE_ROLES: FrozenSet[UserRole] = frozenset(
    {UserRole.ADMIN, UserRole.OPERATOR}
)

ADMIN_ONLY_ROLES: FrozenSet[UserRole] = frozenset({UserRole.ADMIN})

RESPONDER_ACCESS_ROLES: FrozenSet[UserRole] = frozenset(
    {UserRole.ADMIN, UserRole.RESPONDER, UserRole.TRAFFIC_POLICE}
)
