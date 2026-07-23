from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Template(Base, UUIDPKMixin, TimestampMixin):
    """A reusable, versionable PRD structure defined by the user.

    `sections` is a JSON list of objects shaped like:
        {
            "key": "problem_statement",
            "title": "Problem Statement",
            "intent": "2-3 paragraphs framing the user pain",
            "required_fields": [{"name": "impact_table", "type": "table"}],
            "order": 1,
        }
    Keeping this schema-flexible (JSON) is what lets any org's template be
    imported without a code change, per PRD 6.2 / FR-1.
    """

    __tablename__ = "templates"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    product_line: Mapped[str | None] = mapped_column(String(255), nullable=True)
    version: Mapped[str] = mapped_column(String(50), default="1.0")
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    sections: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
