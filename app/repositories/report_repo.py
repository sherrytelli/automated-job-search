from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.all import Report


class ReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        candidate_id: int,
        title: str,
        content: str,
        output_format: str = "markdown",
    ) -> Report:
        """Create a new report."""
        report = Report(
            candidate_id=candidate_id,
            title=title,
            content=content,
            format=output_format,
        )
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)
        return report

    async def get_by_id(self, report_id: int) -> Report | None:
        """Get a report by ID."""
        result = await self.session.execute(
            select(Report).where(Report.id == report_id)
        )
        return result.scalar_one_or_none()

    async def get_candidate_reports(
        self, candidate_id: int, limit: int = 50
    ) -> list[Report]:
        """Get all reports for a candidate, ordered by creation date."""
        result = await self.session.execute(
            select(Report)
            .where(Report.candidate_id == candidate_id)
            .order_by(Report.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def delete(self, report_id: int) -> bool:
        """Delete a report by ID."""
        report = await self.get_by_id(report_id)
        if report:
            await self.session.delete(report)
            await self.session.commit()
            return True
        return False
