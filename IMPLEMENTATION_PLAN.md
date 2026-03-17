# Helpdesk Report Generator - Implementation Plan

## Project Overview
A Python package that generates professional PDF reports from Odoo Helpdesk CSV data, including KPIs, charts, and customizable styling.

---

## Phase 1: Project Setup & Configuration (Tasks 1-6)

### Task 1: Initialize Python Project Structure
- Create package directory structure
- Initialize `pyproject.toml` with dependencies
- Set up virtual environment

### Task 2: Configuration Module
- Create `config.py` - configuration loader
- Create `config/operational_costs.json` - cost configuration template
- Create `config/clients.json` - client list for extraction
- Create `config/kpi_thresholds.json` - KPI benchmark thresholds

### Task 3: Style & Branding System
- Create `templates/style.json` - colors, fonts, spacing
- Create `templates/branding.json` - company name, logo path, contact
- Create default styling constants

### Task 4: Data Loader Module
- Create `data/loader.py` - CSV reading with proper encoding (latin-1)
- Implement column mapping to standard field names
- Add data validation and cleaning
- Handle date parsing from various formats
- Implement date range filtering

### Task 5: CLI Entry Point
- Create `main.py` with Click CLI
- Commands: `generate-report`, `list-kpis`, `validate-data`
- Options: `--start-date`, `--end-date`, `--output`, `--config`
- Add help documentation

### Task 6: Tests - Phase 1
- Test CSV loading with sample data
- Test date parsing
- Test configuration loading
- Test CLI argument parsing

---

## Phase 2: KPI Calculation Engine (Tasks 7-12)

### Task 7: Base KPI Class
- Create `kpis/base.py` - abstract base class
- Define interface: `name`, `calculate()`, `format()`
- Add caching mechanism

### Task 8: Productivity KPIs
Implement in `kpis/productivity.py`:
- **Ticket Volume**: Count tickets by period
- **Tickets Opened vs Solved**: Daily/Monthly comparison
- **Ticket Distribution**: Extract categories from Subject (REGEX patterns)
- **Backlogs**: Open - Resolved calculation

### Task 9: Agent Performance KPIs
Implement in `kpis/agent.py`:
- **Agent Utilization**: Hours per agent / Total hours × 100
- **Average Handle Time**: Total Hours Spent / Resolved tickets
- **Top Staff by Tickets**: Rank by ticket count
- **Top Staff by Time**: Rank by average time per ticket

### Task 10: Category Extraction Engine
- Create regex patterns in `config/categories.json`
- Map keywords: BD, ATG, BOSCAM, AFKOT, CTC, etc.
- Extract action types: CREATION, MODIFICATION, MISE A JOUR, etc.
- Map to categories: User request, Internal affairs, User inquiries

### Task 11: Client Extraction Engine
- Parse client names from Description field
- Use client list from `config/clients.json`
- Match patterns: "BD [CLIENT]", "[CLIENT]", etc.
- Calculate metrics per client

### Task 12: Tests - Phase 2
- Test each KPI calculation with known data
- Test category extraction accuracy
- Test client extraction
- Test date range filtering

---

## Phase 3: Report Generation (Tasks 13-18)

### Task 13: PDF Report Architecture
- Create `reports/generator.py` - main report builder
- Set up ReportLab document canvas
- Define page templates (header, footer, margins)

### Task 14: Chart Generation Engine
- Create `reports/charts.py`
- Implement bar charts (ticket volumes)
- Implement line charts (trends over time)
- Implement pie charts (distribution)
- Implement horizontal bar charts (staff rankings)

### Task 15: Report Sections Implementation
Build each section per template:
1. **Cover Page**: Title, date range, branding
2. **Ticket Volumes**: Monthly & daily charts
3. **By Category**: Pie chart + lifecycle table
4. **Ticket Status**: Stacked bars by type
5. **Closed Rate**: Percentage display with visual
6. **Pending Status**: Age distribution chart
7. **Time Units**: Staff performance tables
8. **Client Management**: Entity metrics table
9. **KPI Summary**: All KPIs in table format

### Task 16: Styling Engine
- Apply colors from `style.json`
- Implement consistent typography
- Add chart styling (gridlines, legends)
- Page numbering

### Task 17: Output Handling
- Save to PDF format
- Add filename with date stamp
- Create output directory if not exists

### Task 18: Tests - Phase 3
- Test PDF generation completes
- Test chart rendering
- Test all sections render
- Test output file validity

---

## Phase 4: Utilities & Polish (Tasks 19-23)

### Task 19: Logging & Error Handling
- Add structured logging
- Handle missing data gracefully
- Validate data completeness before report

### Task 20: Sample Data & Documentation
- Create `data/sample.csv` for testing
- Write `README.md` with usage instructions
- Add inline documentation

### Task 21: User Acceptance Testing
- Generate test report with sample data
- Verify all KPIs calculate correctly
- Verify charts render properly
- Test with different date ranges

### Task 22: Configuration Validation
- Validate config files on load
- Validate CSV data structure
- Provide helpful error messages

### Task 23: Final Integration Test
- Full end-to-end test
- Generate report from actual data sample
- Verify output quality

---

## Phase 5: Deployment & Operation (Tasks 24-26)

### Task 24: Package Installation
- Make package installable via pip
- Test installation in clean environment

### Task 25: Operational Documentation
- Document how to update data source
- Document how to customize styling
- Document how to configure costs

### Task 26: User Handover
- Provide quick start guide
- Document troubleshooting steps
- Explain how to schedule runs

---

## KPI to CSV Mapping Summary

| KPI | CSV Columns | Calculation |
|-----|-------------|-------------|
| Ticket Volume | `Number`, `Created on` | COUNT WHERE created in range |
| Tickets Opened vs Solved | `Created on`, `Close Date`, `State` | COUNT opened - COUNT closed |
| Ticket Distribution | `Subject` | Regex extract + COUNT % |
| Backlogs | `State`, `Is Ticket Closed ?` | COUNT(Open) - COUNT(Resolved) |
| Agent Utilization | `Assign To/Nom`, `Total Hours Spent` | Agent hours / Total hours × 100 |
| Average Handle Time | `Total Hours Spent`, `Close Date` | SUM(Hours) / COUNT(Resolved) |
| Cost per Ticket | Config + `Close Date` | Total Costs / COUNT(Resolved) |
| ROI | Config + KPIs | (Benefits - Costs) / Costs × 100 |

---

## Technology Stack

| Component | Tool | Version |
|-----------|------|---------|
| PDF Generation | ReportLab | 4.0+ |
| Charts | Matplotlib | 3.7+ |
| Data Processing | Pandas | 2.0+ |
| CLI | Click | 8.0+ |
| Config | PyYAML | 6.0+ |
| Testing | pytest | 7.0+ |

---

## CSV Column Mapping

| Original Column | Standard Field Name |
|-----------------|---------------------|
| ID Externe | id |
| Number | ticket_number |
| Subject | subject |
| Email | email |
| Phone | phone |
| Priority | priority |
| Assign To/Nom | assignee |
| Claimer/Nom | requester |
| Claimer/Nom de la société | requester_company |
| Created on | created_at |
| Close Date | closed_at |
| State | state |
| Is Ticket Closed ? | is_closed |
| Remaining Hours to live | remaining_hours |
| Description | description |
| Total Hours Spent | hours_spent |
