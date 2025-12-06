"""Unit tests for ConsumptionRecord model (F081)."""

import pytest
from datetime import datetime, timezone

from app.models.consumption_record import ConsumptionRecord


class TestConsumptionRecordModel:
    """Tests for ConsumptionRecord model."""

    def test_consumption_record_creation_monthly(self):
        """Test creating a valid monthly consumption record."""
        record = ConsumptionRecord(
            consumption_record_id=1,
            usage_record_id=100,
            source_type="monthly",
            source_usage_record_id=None,
            minutes=60
        )
        assert record.consumption_record_id == 1
        assert record.usage_record_id == 100
        assert record.source_type == "monthly"
        assert record.source_usage_record_id is None
        assert record.minutes == 60

    def test_consumption_record_creation_alacarte(self):
        """Test creating a valid a-la-carte consumption record."""
        record = ConsumptionRecord(
            consumption_record_id=2,
            usage_record_id=100,
            source_type="alacarte",
            source_usage_record_id=50,
            minutes=30
        )
        assert record.consumption_record_id == 2
        assert record.usage_record_id == 100
        assert record.source_type == "alacarte"
        assert record.source_usage_record_id == 50
        assert record.minutes == 30

    def test_alacarte_has_source_usage_record_id(self):
        """Test that alacarte records can have source_usage_record_id."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="alacarte",
            source_usage_record_id=2,
            minutes=30
        )
        assert record.source_usage_record_id == 2

    def test_monthly_has_null_source_usage_record_id(self):
        """Test that monthly records have NULL source_usage_record_id."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="monthly",
            source_usage_record_id=None,
            minutes=30
        )
        assert record.source_usage_record_id is None

    def test_repr(self):
        """Test string representation."""
        record = ConsumptionRecord(
            consumption_record_id=1,
            usage_record_id=100,
            source_type="monthly",
            minutes=60
        )
        repr_str = repr(record)
        assert "ConsumptionRecord" in repr_str
        assert "monthly" in repr_str
        assert "60" in repr_str

    def test_repr_alacarte(self):
        """Test string representation for alacarte."""
        record = ConsumptionRecord(
            consumption_record_id=2,
            usage_record_id=100,
            source_type="alacarte",
            source_usage_record_id=50,
            minutes=30
        )
        repr_str = repr(record)
        assert "ConsumptionRecord" in repr_str
        assert "alacarte" in repr_str
        assert "30" in repr_str

    def test_source_type_values(self):
        """Test valid source_type values."""
        # Monthly
        monthly_record = ConsumptionRecord(
            usage_record_id=1,
            source_type="monthly",
            minutes=60
        )
        assert monthly_record.source_type == "monthly"

        # Alacarte
        alacarte_record = ConsumptionRecord(
            usage_record_id=1,
            source_type="alacarte",
            source_usage_record_id=50,
            minutes=30
        )
        assert alacarte_record.source_type == "alacarte"

    def test_minutes_field(self):
        """Test minutes field stores positive values."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="monthly",
            minutes=120
        )
        assert record.minutes == 120


class TestConsumptionRecordConstraints:
    """Tests for ConsumptionRecord model constraints.

    Note: These tests validate that the model has the correct constraints
    defined. Database constraint enforcement is tested in integration tests.
    """

    def test_table_args_has_source_type_constraint(self):
        """Test that source_type constraint is defined."""
        table_args = ConsumptionRecord.__table_args__
        constraint_names = [c.name for c in table_args if hasattr(c, 'name')]
        # SQLAlchemy adds table prefix automatically
        assert any("valid_source_type" in name for name in constraint_names)

    def test_table_args_has_positive_minutes_constraint(self):
        """Test that positive_minutes constraint is defined."""
        table_args = ConsumptionRecord.__table_args__
        constraint_names = [c.name for c in table_args if hasattr(c, 'name')]
        # SQLAlchemy adds table prefix automatically
        assert any("positive_minutes" in name for name in constraint_names)

    def test_tablename(self):
        """Test that tablename is correct."""
        assert ConsumptionRecord.__tablename__ == "consumption_records"

    def test_usage_record_id_not_nullable(self):
        """Test that usage_record_id column is not nullable."""
        column = ConsumptionRecord.__table__.c.usage_record_id
        assert column.nullable is False

    def test_source_type_not_nullable(self):
        """Test that source_type column is not nullable."""
        column = ConsumptionRecord.__table__.c.source_type
        assert column.nullable is False

    def test_minutes_not_nullable(self):
        """Test that minutes column is not nullable."""
        column = ConsumptionRecord.__table__.c.minutes
        assert column.nullable is False

    def test_source_usage_record_id_nullable(self):
        """Test that source_usage_record_id column is nullable."""
        column = ConsumptionRecord.__table__.c.source_usage_record_id
        assert column.nullable is True
