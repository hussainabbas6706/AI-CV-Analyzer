from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gmail import GmailAccount, GmailAttachment, GmailEmail


class GmailRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert_account(
        self,
        *,
        user_id: int,
        google_account_id: str,
        email_address: str,
        encrypted_access_token: str | None,
        encrypted_refresh_token: str | None,
        token_expiry: datetime | None,
        scopes: str | None,
    ) -> GmailAccount:
        result = await self.session.execute(
            select(GmailAccount).where(GmailAccount.google_account_id == google_account_id)
        )
        account = result.scalar_one_or_none()
        if account is None:
            account = GmailAccount(
                user_id=user_id,
                google_account_id=google_account_id,
                email_address=email_address,
                status="active",
                encrypted_access_token=encrypted_access_token,
                encrypted_refresh_token=encrypted_refresh_token,
                token_expiry=token_expiry,
                scopes=scopes,
            )
            self.session.add(account)
        else:
            account.user_id = user_id
            account.email_address = email_address
            account.status = "active"
            account.encrypted_access_token = encrypted_access_token
            if encrypted_refresh_token is not None:
                account.encrypted_refresh_token = encrypted_refresh_token
            account.token_expiry = token_expiry
            account.scopes = scopes
        await self.session.flush()
        return account

    async def list_for_user(self, *, user_id: int) -> list[GmailAccount]:
        result = await self.session.execute(
            select(GmailAccount)
            .where(GmailAccount.user_id == user_id)
            .order_by(GmailAccount.created_at.desc())
        )
        return list(result.scalars().all())

    async def list_active_accounts(self) -> list[GmailAccount]:
        result = await self.session.execute(
            select(GmailAccount).where(GmailAccount.status == "active")
        )
        return list(result.scalars().all())

    async def get_for_user(self, *, public_id: UUID, user_id: int) -> GmailAccount | None:
        result = await self.session.execute(
            select(GmailAccount).where(
                GmailAccount.public_id == public_id,
                GmailAccount.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def mark_status(self, *, account: GmailAccount, status: str) -> None:
        account.status = status
        await self.session.flush()

    async def update_tokens(
        self,
        *,
        account: GmailAccount,
        encrypted_access_token: str | None,
        token_expiry: datetime | None,
    ) -> None:
        account.encrypted_access_token = encrypted_access_token
        account.token_expiry = token_expiry
        await self.session.flush()

    async def delete_account(self, *, account: GmailAccount) -> None:
        await self.session.delete(account)
        await self.session.flush()

    async def get_or_create_email(
        self,
        *,
        gmail_account_id: int,
        gmail_message_id: str,
        subject: str | None,
        sender: str | None,
        received_at: datetime | None,
    ) -> GmailEmail:
        result = await self.session.execute(
            select(GmailEmail).where(GmailEmail.gmail_message_id == gmail_message_id)
        )
        existing = result.scalar_one_or_none()
        if existing is not None:
            return existing
        email = GmailEmail(
            gmail_account_id=gmail_account_id,
            gmail_message_id=gmail_message_id,
            subject=subject,
            sender=sender,
            received_at=received_at,
        )
        self.session.add(email)
        await self.session.flush()
        return email

    async def attachment_exists(
        self,
        *,
        gmail_email_id: int,
        gmail_attachment_id: str,
    ) -> bool:
        result = await self.session.execute(
            select(GmailAttachment.id).where(
                GmailAttachment.gmail_email_id == gmail_email_id,
                GmailAttachment.gmail_attachment_id == gmail_attachment_id,
            )
        )
        return result.scalar_one_or_none() is not None

    async def create_attachment(
        self,
        *,
        gmail_email_id: int,
        gmail_attachment_id: str,
        filename: str,
        mime_type: str | None,
        cv_file_id: int | None,
        processing_status: str,
    ) -> GmailAttachment:
        attachment = GmailAttachment(
            gmail_email_id=gmail_email_id,
            gmail_attachment_id=gmail_attachment_id,
            filename=filename,
            mime_type=mime_type,
            cv_file_id=cv_file_id,
            processing_status=processing_status,
        )
        self.session.add(attachment)
        await self.session.flush()
        return attachment
