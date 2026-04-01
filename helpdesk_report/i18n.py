"""Internationalization (i18n) module for helpdesk report generator."""
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

DEFAULT_LANG = "en"
AVAILABLE_LANGS = ["en", "fr"]


class I18n:
    """Translation manager for the helpdesk report generator."""

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize i18n with translations.

        Args:
            config_dir: Path to config directory containing i18n folder
        """
        self._translations: Dict[str, Dict[str, Any]] = {}
        self._current_lang = DEFAULT_LANG
        self._load_all_translations(config_dir)

    def _load_all_translations(self, config_dir: Optional[Path] = None) -> None:
        """Load all translation files.

        Args:
            config_dir: Path to config directory
        """
        if config_dir is None:
            config_dir = Path(__file__).parent.parent / "config"
        
        i18n_dir = config_dir / "i18n"
        
        for lang in AVAILABLE_LANGS:
            lang_file = i18n_dir / f"{lang}.json"
            if lang_file.exists():
                try:
                    with open(lang_file, "r", encoding="utf-8") as f:
                        self._translations[lang] = json.load(f)
                    logger.debug(f"Loaded translations for language: {lang}")
                except Exception as e:
                    logger.warning(f"Failed to load translations for {lang}: {e}")
            else:
                logger.warning(f"Translation file not found: {lang_file}")

    def set_language(self, lang: str) -> None:
        """Set the current language.

        Args:
            lang: Language code (en or fr)
        """
        if lang in AVAILABLE_LANGS:
            self._current_lang = lang
        else:
            logger.warning(f"Language {lang} not available, falling back to {DEFAULT_LANG}")
            self._current_lang = DEFAULT_LANG

    def get_language(self) -> str:
        """Get the current language code.

        Returns:
            Current language code
        """
        return self._current_lang

    def t(self, key: str, default: Optional[str] = None, lang: Optional[str] = None) -> str:
        """Translate a key to the current language.

        Args:
            key: Dot-separated key path (e.g., "sections.ticket_volumes")
            default: Default value if key not found
            lang: Override language (optional)

        Returns:
            Translated string or default
        """
        use_lang = lang if lang else self._current_lang
        
        if use_lang not in self._translations:
            use_lang = DEFAULT_LANG
        
        if use_lang not in self._translations:
            return default if default else key
        
        translations = self._translations[use_lang]
        
        keys = key.split(".")
        value = translations
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                if use_lang != DEFAULT_LANG and DEFAULT_LANG in self._translations:
                    default_value = self._translations[DEFAULT_LANG]
                    for dk in keys:
                        if isinstance(default_value, dict) and dk in default_value:
                            default_value = default_value[dk]
                        else:
                            break
                    else:
                        return default_value if default_value != translations else (default if default else key)
                return default if default else key
        
        return value if isinstance(value, str) else (default if default else key)

    def get_all_translations(self, lang: Optional[str] = None) -> Dict[str, Any]:
        """Get all translations for a language.

        Args:
            lang: Language code (optional, uses current if not provided)

        Returns:
            Dictionary of all translations
        """
        use_lang = lang if lang else self._current_lang
        return self._translations.get(use_lang, self._translations.get(DEFAULT_LANG, {}))


def get_i18n(config_dir: Optional[Path] = None, lang: str = "en") -> I18n:
    """Get an i18n instance with the specified language.

    Args:
        config_dir: Path to config directory
        lang: Language code

    Returns:
        I18n instance
    """
    i18n = I18n(config_dir)
    i18n.set_language(lang)
    return i18n