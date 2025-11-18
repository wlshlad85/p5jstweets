"""Market data pipeline services.

Provides high-level services for data ingestion, quality checking, and reporting.
"""

from .data_ingestion import IngestionService

__all__ = ["IngestionService"]
