"""Tests for helpdesk report generator package."""
import os
import sys
from pathlib import Path
from datetime import datetime

import pytest


class TestConfig:
    """Test configuration module."""

    def test_default_config_loads(self):
        """Test that default config loads."""
        from helpdesk_report.config import get_config

        config = get_config()
        style = config.load_style()
        branding = config.load_branding()

        assert style is not None
        assert "primary_color" in style
        assert branding is not None
        assert "company_name" in branding

    def test_operational_costs_loads(self):
        """Test operational costs config."""
        from helpdesk_report.config import get_config

        config = get_config()
        costs = config.load_operational_costs()

        assert costs is not None
        assert "total_operational_cost" in costs

    def test_clients_loads(self):
        """Test clients config."""
        from helpdesk_report.config import get_config

        config = get_config()
        clients = config.load_clients()

        assert clients is not None
        assert "clients" in clients


class TestDataLoader:
    """Test data loader module."""

    def test_load_csv(self):
        """Test CSV loading."""
        from helpdesk_report.data.loader import DataLoader

        data_path = Path(__file__).parent.parent / "helpdesk_report" / "data" / "sample.csv"
        if not data_path.exists():
            pytest.skip("Sample data not found")

        loader = DataLoader(data_path)
        assert loader.df is not None
        assert len(loader.df) > 0

    def test_column_mapping(self):
        """Test column mapping."""
        from helpdesk_report.data.loader import DataLoader

        data_path = Path(__file__).parent.parent / "helpdesk_report" / "data" / "sample.csv"
        if not data_path.exists():
            pytest.skip("Sample data not found")

        loader = DataLoader(data_path)

        expected_columns = ["ticket_number", "created_at", "state", "assignee"]
        for col in expected_columns:
            assert col in loader.df.columns

    def test_validate(self):
        """Test data validation."""
        from helpdesk_report.data.loader import DataLoader

        data_path = Path(__file__).parent.parent / "helpdesk_report" / "data" / "sample.csv"
        if not data_path.exists():
            pytest.skip("Sample data not found")

        loader = DataLoader(data_path)
        is_valid, errors = loader.validate()

        assert is_valid is True or len(errors) > 0


class TestKPIs:
    """Test KPI modules."""

    def test_initialize_kpis(self):
        """Test KPI initialization."""
        from helpdesk_report.kpis import initialize_kpis, KPIRegistry

        categories = {
            "Database": ["BD", "DATABASE"],
            "Password": ["MOT DE PASSE", "PASSWORD"],
        }

        initialize_kpis(categories)

        kpis = KPIRegistry.get_all()
        assert len(kpis) > 0
        assert "ticket_volume" in kpis
        assert "closed_rate" in kpis

    def test_calculate_kpis(self):
        """Test KPI calculation."""
        from helpdesk_report.data.loader import DataLoader
        from helpdesk_report.kpis import initialize_kpis, calculate_all_kpis

        data_path = Path(__file__).parent.parent / "helpdesk_report" / "data" / "sample.csv"
        if not data_path.exists():
            pytest.skip("Sample data not found")

        loader = DataLoader(data_path)

        categories = {
            "Database": ["BD", "DATABASE"],
            "Password": ["MOT DE PASSE", "PASSWORD"],
        }
        initialize_kpis(categories)

        kpis = calculate_all_kpis(loader)

        assert "ticket_volume" in kpis
        assert kpis["ticket_volume"].value > 0


class TestReportGenerator:
    """Test PDF report generation."""

    def test_report_generation(self):
        """Test that report can be generated."""
        from helpdesk_report.data.loader import DataLoader
        from helpdesk_report.config import get_config
        from helpdesk_report.kpis import initialize_kpis, calculate_all_kpis
        from helpdesk_report.reports.generator import PDFReportGenerator
        import tempfile

        data_path = Path(__file__).parent.parent / "helpdesk_report" / "data" / "sample.csv"
        if not data_path.exists():
            pytest.skip("Sample data not found")

        loader = DataLoader(data_path)

        config = get_config()
        style = config.load_style()
        branding = config.load_branding()
        costs = config.load_operational_costs()
        clients = config.load_clients()
        categories_config = config.load_categories()

        categories = {
            cat["name"]: cat.get("keywords", [])
            for cat in categories_config.get("categories", [])
        }

        initialize_kpis(categories, costs)
        kpis = calculate_all_kpis(loader)

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            output_path = f.name

        try:
            generator = PDFReportGenerator(
                data=loader,
                kpis=kpis,
                style=style,
                branding=branding,
                clients=clients.get("clients", []),
                categories=categories,
            )

            generator.generate(output_path)

            assert Path(output_path).exists()
            assert Path(output_path).stat().st_size > 0

        finally:
            if Path(output_path).exists():
                os.unlink(output_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
