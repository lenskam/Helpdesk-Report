"""CLI entry point for helpdesk report generator."""
import logging
import sys
import os
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import click

from helpdesk_report.config import get_config
from helpdesk_report.data.loader import DataLoader
from helpdesk_report.kpis import calculate_all_kpis, initialize_kpis
from helpdesk_report.reports.generator import PDFReportGenerator
from helpdesk_report.i18n import get_i18n


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Helpdesk Report Generator - Generate PDF reports from helpdesk data."""
    pass


@cli.command()
@click.option(
    "--data-source",
    "-d",
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help="Path to the helpdesk CSV data source",
)
@click.option(
    "--start-date",
    "-s",
    type=str,
    help="Start date (YYYY-MM-DD)",
)
@click.option(
    "--end-date",
    "-e",
    type=str,
    help="End date (YYYY-MM-DD)",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    help="Output PDF file path",
)
@click.option(
    "--config-dir",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    help="Configuration directory",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Enable verbose logging",
)
@click.option(
    "--lang",
    "-l",
    type=click.Choice(["en", "fr", "both"]),
    default="both",
    help="Language for the report (en: English, fr: French, both: both languages)",
)
def generate_report(
    data_source: Path,
    start_date: str,
    end_date: str,
    output: Path,
    config_dir: Path,
    verbose: bool,
    lang: str,
):
    """Generate a PDF helpdesk report."""
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        logger.info("Starting report generation...")

        config = get_config(config_dir) if config_dir else get_config()
        
        i18n_config_dir = config_dir if config_dir else None
        if config_dir is None:
            i18n_config_dir = Path(__file__).parent / "config"

        categories_config = config.load_categories()
        clients_config = config.load_clients()

        categories = {
            cat["name"]: cat.get("keywords", [])
            for cat in categories_config.get("categories", [])
        }

        initialize_kpis(categories)

        logger.info(f"Loading data from {data_source}")
        loader = DataLoader(data_source, config)

        is_valid, errors = loader.validate()
        if not is_valid:
            click.echo(f"Data validation failed: {errors}", err=True)
            sys.exit(1)

        if start_date or end_date:
            logger.info(f"Filtering by date range: {start_date} to {end_date}")
            loader = loader.filter_by_date_range(start_date, end_date)

        logger.info("Calculating KPIs...")
        kpi_results = calculate_all_kpis(loader)

        for name, result in kpi_results.items():
            logger.info(f"  {name}: {result.format_value()}")

        style = config.load_style()
        branding = config.load_branding()
        
        stats = loader.get_summary_stats()
        date_range = stats.get("date_range", {})
        max_date = date_range.get("max")
        
        if max_date:
            period_str = max_date.strftime("%Y-%m")
        else:
            period_str = datetime.now().strftime("%Y-%m")

        languages = ["en", "fr"] if lang == "both" else [lang]
        
        for language in languages:
            logger.info(f"Generating PDF report in {language}...")
            
            i18n = get_i18n(i18n_config_dir, language)
            
            if output is None:
                output_dir = Path(__file__).parent / "outputs"
                output_dir.mkdir(parents=True, exist_ok=True)
                output_path = output_dir / f"helpdesk-report_{period_str}_{language.upper()}.pdf"
            else:
                if lang == "both":
                    base = output.stem
                    ext = output.suffix
                    parent = output.parent
                    output_path = parent / f"{base}_{language.upper()}{ext}"
                else:
                    output_path = output

            generator = PDFReportGenerator(
                data=loader,
                kpis=kpi_results,
                style=style,
                branding=branding,
                clients=clients_config.get("clients", []),
                categories=categories,
                i18n=i18n,
                config_dir=i18n_config_dir,
            )

            generator.generate(output_path)

            click.echo(f"Report generated successfully: {output_path}")

    except Exception as e:
        logger.exception("Failed to generate report")
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
def list_kpis():
    """List all available KPIs."""
    from helpdesk_report.kpis import initialize_kpis

    config = get_config()
    categories_config = config.load_categories()
    categories = {
        cat["name"]: cat.get("keywords", [])
        for cat in categories_config.get("categories", [])
    }

    initialize_kpis(categories)

    from helpdesk_report.kpis import KPIRegistry

    click.echo("Available KPIs:\n")
    click.echo(
        f"{'Name':<30} {'Category':<20} {'Unit':<15} Description"
    )
    click.echo("-" * 90)

    for kpi in KPIRegistry.list_kpis():
        click.echo(
            f"{kpi['name']:<30} {kpi['category']:<20} {kpi['unit']:<15} "
            f"{kpi['description']}"
        )


@cli.command()
@click.option(
    "--data-source",
    "-d",
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help="Path to the helpdesk CSV data source",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Show detailed validation results",
)
def validate_data(data_source: Path, verbose: bool):
    """Validate the helpdesk data source."""
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        logger.info(f"Validating data source: {data_source}")
        loader = DataLoader(data_source)

        is_valid, errors = loader.validate()

        if is_valid:
            click.echo("Data validation PASSED")
            stats = loader.get_summary_stats()
            click.echo(f"\nSummary Statistics:")
            click.echo(f"  Total tickets: {stats['total_tickets']}")
            click.echo(f"  Open tickets: {stats['open_tickets']}")
            click.echo(f"  Closed tickets: {stats['closed_tickets']}")
            click.echo(f"  Total hours: {stats['total_hours_spent']:.2f}")
            click.echo(f"  Unique assignees: {stats['unique_assignees']}")
            click.echo(f"  Unique requesters: {stats['unique_requesters']}")
            click.echo(
                f"  Date range: {stats['date_range']['min']} to "
                f"{stats['date_range']['max']}"
            )
        else:
            click.echo("Data validation FAILED", err=True)
            for error in errors:
                click.echo(f"  - {error}", err=True)
            sys.exit(1)

    except Exception as e:
        logger.exception("Data validation error")
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
