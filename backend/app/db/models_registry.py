"""Import every ORM model so string relationship targets can be resolved.

This module is the single place new models are registered. Import it for the
side effect only; it does not re-export model classes.
"""

from app.modules.documents.models.document import Document
from app.modules.documents.models.document_tag import DocumentTag
from app.modules.organisations.models.join_request import JoinRequest
from app.modules.organisations.models.organisation import Organisation
from app.modules.organisations.models.organisation_member import OrganisationMember
from app.modules.organisations.models.tag import Tag
from app.modules.users.models.email_verification_token import EmailVerificationToken
from app.modules.users.models.user import User

__all__ = [
    "Document",
    "DocumentTag",
    "EmailVerificationToken",
    "JoinRequest",
    "Organisation",
    "OrganisationMember",
    "Tag",
    "User",
]
