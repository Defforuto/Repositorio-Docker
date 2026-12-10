from rest_framework.permissions import BasePermissions
from accounts.models import User

MANAGEMENT_ROLES = [User.Role.ADMIN, User.Role.ANALYST]

def is_management_user(user):
    """Retorna True si el usiuario es analista o administrador"""
    return bool(user and user.is_autenticated and getattr (user, "role", None) in MANAGEMENT_ROLES)

class IsAnalistOrAdminForUpdate(BaseException):
    message = "No tiene permisos para realizar esta acción"
    def has_permission(self, request, view):
        if view.action in ["update", "partial_update"]:
            return is_management_user(request.user)
        return True