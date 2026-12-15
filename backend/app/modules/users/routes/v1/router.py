from fastapi import APIRouter

from app.api.errors import http_error
from app.core.exceptions import AppError
from app.modules.users.dependencies import CurrentUser, DbSession
from app.modules.users.schema import (
    DefaultOrganisationRequest,
    LoginRequest,
    RegisterRequest,
    ResendVerificationRequest,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.modules.users.services import UserService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserResponse)
async def register(body: RegisterRequest, db: DbSession) -> UserResponse:
    try:
        return await UserService(db).register(body.email, body.password, body.full_name)
    except AppError as exc:
        raise http_error(exc) from exc


@router.post("/verify-email")
async def verify_email(body: VerifyEmailRequest, db: DbSession) -> dict[str, bool]:
    try:
        return await UserService(db).verify_email(body.token)
    except AppError as exc:
        raise http_error(exc) from exc


@router.post("/resend-verification")
async def resend_verification(
    body: ResendVerificationRequest,
    db: DbSession,
) -> dict[str, bool]:
    try:
        return await UserService(db).resend_verification(body.email)
    except AppError as exc:
        raise http_error(exc) from exc


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: DbSession) -> TokenResponse:
    try:
        return await UserService(db).login(body.email, body.password)
    except AppError as exc:
        raise http_error(exc) from exc


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser, db: DbSession) -> UserResponse:
    try:
        return await UserService(db).me(user)
    except AppError as exc:
        raise http_error(exc) from exc


@router.patch("/me/default-organisation", response_model=UserResponse)
async def set_default_organisation(
    body: DefaultOrganisationRequest,
    user: CurrentUser,
    db: DbSession,
) -> UserResponse:
    try:
        return await UserService(db).set_default_organisation(user, body.organisation_uuid)
    except AppError as exc:
        raise http_error(exc) from exc
