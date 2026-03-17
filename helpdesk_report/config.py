"""Configuration module for helpdesk report generator."""
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

CONFIG_DIR = Path(__file__).parent / "config"
TEMPLATES_DIR = Path(__file__).parent / "templates"


class Config:
    """Configuration manager for the helpdesk report generator."""

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize configuration.

        Args:
            config_dir: Optional custom config directory path
        """
        self.config_dir = config_dir or CONFIG_DIR
        self.templates_dir = TEMPLATES_DIR

    def load_json(self, filename: str) -> Dict[str, Any]:
        """Load a JSON configuration file.

        Args:
            filename: Name of the JSON file to load

        Returns:
            Dictionary containing the configuration
        """
        filepath = self.config_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"Configuration file not found: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_operational_costs(self) -> Dict[str, Any]:
        """Load operational costs configuration."""
        return self.load_json("operational_costs.json")

    def load_clients(self) -> Dict[str, Any]:
        """Load clients configuration."""
        return self.load_json("clients.json")

    def load_kpi_thresholds(self) -> Dict[str, Any]:
        """Load KPI thresholds configuration."""
        return self.load_json("kpi_thresholds.json")

    def load_categories(self) -> Dict[str, Any]:
        """Load categories configuration."""
        return self.load_json("categories.json")

    def load_style(self) -> Dict[str, Any]:
        """Load style configuration."""
        filepath = self.templates_dir / "style.json"
        if not filepath.exists():
            return self._default_style()
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_branding(self) -> Dict[str, Any]:
        """Load branding configuration."""
        filepath = self.templates_dir / "branding.json"
        if not filepath.exists():
            return self._default_branding()
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def _default_style(self) -> Dict[str, Any]:
        """Return default style configuration."""
        return {
            "primary_color": "#1E3A5F",
            "secondary_color": "#4A90A4",
            "accent_color": "#F5A623",
            "success_color": "#27AE60",
            "warning_color": "#F39C12",
            "danger_color": "#E74C3C",
            "background_color": "#FFFFFF",
            "text_color": "#2C3E50",
            "light_text_color": "#7F8C8D",
            "font_family": "Helvetica",
            "font_family_bold": "Helvetica-Bold",
            "title_font_size": 24,
            "heading_font_size": 16,
            "subheading_font_size": 14,
            "body_font_size": 10,
            "small_font_size": 8,
            "page_margin": 40,
            "chart_colors": [
                "#1E3A5F",
                "#4A90A4",
                "#F5A623",
                "#27AE60",
                "#E74C3C",
                "#9B59B6",
                "#3498DB",
                "#E67E22",
            ],
        }

    def _default_branding(self) -> Dict[str, Any]:
        """Return default branding configuration."""
        return {
            "company_name": "ITS Department",
            "report_title": "IT Helpdesk Monthly Report",
            "logo_path": None,
            "contact_email": "its@company.com",
            "contact_phone": "",
            "website": "",
            "address": "",
        }

    def save_style(self, style: Dict[str, Any]) -> None:
        """Save style configuration to file."""
        filepath = self.templates_dir / "style.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(style, f, indent=4)

    def save_branding(self, branding: Dict[str, Any]) -> None:
        """Save branding configuration to file."""
        filepath = self.templates_dir / "branding.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(branding, f, indent=4)


_default_config = None


def get_config(config_dir: Optional[Path] = None) -> Config:
    """Get the default configuration instance.

    Args:
        config_dir: Optional custom config directory

    Returns:
        Config instance
    """
    global _default_config
    if _default_config is None or config_dir is not None:
        _default_config = Config(config_dir)
    return _default_config
