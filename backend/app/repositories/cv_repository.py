from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.core import CvFile


class CvRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        owner_id: int,
        storage_key: str,
        original_filename: str,
        mime_type: str,
        size_bytes: int,
        source: str,
    ) -> CvFile:
        cv_file = CvFile(
            owner_id=owner_id,
            storage_key=storage_key,
            original_filename=original_filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            source=source,
        )
        self.session.add(cv_file)
        await self.session.flush()
        return cv_file

    async def get_for_owner(self, *, public_id, owner_id: int) -> CvFile | None:
        result = await self.session.execute(
            select(CvFile).where(
                CvFile.public_id == public_id,
                CvFile.owner_id == owner_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_owner(self, *, owner_id: int) -> list[CvFile]:
        result = await self.session.execute(
            select(CvFile)
            .where(CvFile.owner_id == owner_id)
            .order_by(CvFile.created_at.desc())
        )
        return list(result.scalars().all())
