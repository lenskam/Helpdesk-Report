# Helpdesk Report Generator

A Python package that generates professional PDF reports from Odoo Helpdesk CSV data, including KPIs, charts, and customizable styling.

## Features

- **Data Loading**: Read and process Odoo Helpdesk CSV exports
- **KPI Calculations**: 
  - Productivity KPIs (ticket volume, distribution, backlog, closure rate)
  - Agent Performance KPIs (utilization, handle time, top performers)
  - Financial KPIs (cost per ticket, ROI)
- **PDF Generation**: Professional multi-page PDF reports with charts
- **Customizable**: Easy-to-modify configuration files for styling and branding
- **CLI Interface**: Simple command-line interface for report generation

## Installation

```bash
# Install dependencies
pip install -e .

# Or install with dev dependencies
pip install -e ".[dev]"
```

## Quick Start

```bash
# Generate a report with default settings
helpdesk-report generate-report -d data/helpdesk.support_source.csv

# Generate a report with date range
helpdesk-report generate-report -d data/helpdesk.support_source.csv \
    --start-date 2026-01-01 \
    --end-date 2026-03-31 \
    --output my_report.pdf

# List available KPIs
helpdesk-report list-kpis

# Validate data source
helpdesk-report validate-data -d data/helpdesk.support_source.csv
```

## Configuration

### Style Configuration

Edit `helpdesk_report/templates/style.json` to customize:
- Colors (primary, secondary, accent, etc.)
- Fonts and font sizes
- Chart colors
- Table styles
- Page margins

### Branding Configuration

Edit `helpdesk_report/templates/branding.json` to customize:
- Company name
- Report title
- Logo path
- Contact information
- Footer text

### Operational Costs

Edit `helpdesk_report/config/operational_costs.json` to set:
- Staff salaries
- Software licenses
- Infrastructure costs
- Other operational expenses
- Benefits/savings values for ROI calculation

### Clients Configuration

Edit `helpdesk_report/config/clients.json` to add your client list for client management reporting.

### Categories Configuration

Edit `helpdesk_report/config/categories.json` to define:
- Category keywords for ticket classification
- Action types
- Priority mapping

## Project Structure

```
helpdesk_report/
├── __init__.py
├── main.py                 # CLI entry point
├── config.py               # Configuration loader
├── config/
│   ├── operational_costs.json
│   ├── clients.json
│   ├── categories.json
│   └── kpi_thresholds.json
├── data/
│   ├── loader.py           # CSV data loading
│   └── sample.csv          # Sample data
├── kpis/
│   ├── __init__.py
│   ├── base.py             # Base KPI classes
│   ├── productivity.py     # Productivity KPIs
│   ├── agent.py            # Agent performance KPIs
│   └── financial.py        # Financial KPIs
├── reports/
│   ├── __init__.py
│   └── generator.py        # PDF generation
└── templates/
    ├── style.json
    └── branding.json
```

## KPI Mapping

| KPI | Data Source | Formula |
|-----|-------------|---------|
| Ticket Volume | `Number`, `Created on` | COUNT |
| Ticket Distribution | `Subject` | COUNT % by category |
| Backlogs | `State`, `Is Closed` | Open - Resolved |
| Closed Rate | `Is Closed ?` | Closed / Total % |
| Agent Utilization | `Assign To/Nom`, `Hours Spent` | Agent hours / Total |
| Avg Handle Time | `Total Hours Spent`, `Closed` | Total Hours / Closed |
| Cost per Ticket | Config + `Closed` | Total Cost / Closed |
| ROI | Config + KPIs | (Benefits - Cost) / Cost % |

## CSV Column Mapping

The package maps Odoo CSV columns to standard names:

| Original Column | Standard Name |
|-----------------|---------------|
| ID Externe | id |
| Number | ticket_number |
| Subject | subject |
| Assign To/Nom | assignee |
| Claimer/Nom | requester |
| Created on | created_at |
| Close Date | closed_at |
| State | state |
| Is Ticket Closed ? | is_closed |
| Total Hours Spent | hours_spent |

## Requirements

- Python 3.9+
- pandas >= 2.0.0
- reportlab >= 4.0.0
- matplotlib >= 3.7.0
- click >= 8.0.0
- pyyaml >= 6.0.0
- python-dateutil >= 2.8.0

## Development

```bash
# Run tests
pytest tests/ -v

# Format code
black helpdesk_report/

# Lint code
ruff check helpdesk_report/
```

## License

MIT License
