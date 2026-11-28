
from sqlalchemy import Column, Integer, String, Text, Date, ForeignKey

from app.database.base import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    document_type = Column(String(100), nullable=False)

    description = Column(Text, nullable=True)

    document_date = Column(Date, nullable=False)

    status = Column(String(50), default="uploaded", nullable=False)

    owner_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    # File information
    file_path = Column(
        String(500),
        nullable=True
    )

    original_filename = Column(
        String(255),
        nullable=True
    )
