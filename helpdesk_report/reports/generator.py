"""PDF report generator using ReportLab."""
import io
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas

matplotlib.use("Agg")
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import (
    ParagraphStyle,
    getSampleStyleSheet,
)
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    Image,
    PageBreak,
    Flowable,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

logger = logging.getLogger(__name__)


class ReportTheme:
    """Theme configuration for the PDF report."""

    def __init__(self, style: Dict[str, Any], branding: Dict[str, Any]):
        """Initialize theme with style and branding.

        Args:
            style: Style configuration
            branding: Branding configuration
        """
        self.style = style
        self.branding = branding
        self.styles = getSampleStyleSheet()

        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Set up custom paragraph styles."""
        self.styles.add(
            ParagraphStyle(
                name="ReportTitle",
                parent=self.styles["Title"],
                fontSize=self.style.get("title_font_size", 24),
                textColor=colors.HexColor(self.style.get("primary_color", "#1E3A5F")),
                spaceAfter=20,
                alignment=TA_CENTER,
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="SectionHeading",
                parent=self.styles["Heading1"],
                fontSize=self.style.get("heading_font_size", 16),
                textColor=colors.HexColor(self.style.get("primary_color", "#1E3A5F")),
                spaceAfter=10,
                spaceBefore=15,
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="SubHeading",
                parent=self.styles["Heading2"],
                fontSize=self.style.get("subheading_font_size", 14),
                textColor=colors.HexColor(self.style.get("secondary_color", "#4A90A4")),
                spaceAfter=8,
                spaceBefore=10,
            )
        )

    def get_color(self, color_name: str) -> colors.Color:
        """Get a color from the style."""
        hex_color = self.style.get(color_name, "#000000")
        return colors.HexColor(hex_color)

    def get_font(self, font_type: str = "normal") -> str:
        """Get a font family."""
        fonts = {
            "normal": self.style.get("font_family", "Helvetica"),
            "bold": self.style.get("font_family_bold", "Helvetica-Bold"),
            "italic": self.style.get("font_family_italic", "Helvetica-Oblique"),
        }
        return fonts.get(font_type, "Helvetica")


class ChartGenerator:
    """Generate charts for the PDF report."""

    def __init__(self, theme: ReportTheme, config_dir: Optional[Path] = None):
        """Initialize chart generator.

        Args:
            theme: Report theme
            config_dir: Optional path to config directory for chart thresholds
        """
        self.theme = theme
        self.config_dir = config_dir
        self.chart_colors = self.theme.style.get(
            "chart_colors", ["#1E3A5F", "#4A90A4", "#F5A623"]
        )
        self._load_chart_thresholds()

    def _load_chart_thresholds(self):
        """Load chart color thresholds from config."""
        import json
        self.chart_thresholds = {}
        
        if self.config_dir is None:
            config_dir = Path(__file__).parent.parent / "config"
        else:
            config_dir = self.config_dir
            
        thresholds_file = config_dir / "kpi_thresholds.json"
        
        if thresholds_file.exists():
            try:
                with open(thresholds_file, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    self.chart_thresholds = config.get("chart_colors", {})
            except Exception as e:
                logger.warning(f"Failed to load chart thresholds: {e}")

    def create_bar_chart(
        self,
        data: Dict[str, float],
        title: str,
        xlabel: str = "",
        ylabel: str = "",
        width: float = 6,
        height: float = 3.5,
        color_scale: Optional[str] = None,
        legend_info: Optional[str] = None,
    ) -> Image:
        """Create a bar chart.

        Args:
            data: Dictionary of labels to values
            title: Chart title
            xlabel: X-axis label
            ylabel: Y-axis label
            width: Chart width in inches
            height: Chart height in inches
            color_scale: Type of color scale to use ('ticket_volume', 'close_rate')
            legend_info: Additional legend text to display below chart

        Returns:
            ReportLab Image object
        """
        fig, ax = plt.subplots(figsize=(width, height), dpi=100)

        labels = list(data.keys())
        values = list(data.values())

        if color_scale and color_scale in self.chart_thresholds:
            scale_config = self.chart_thresholds[color_scale]
            colors_list = scale_config.get("colors", {})
            thresholds = scale_config.copy()
            
            bar_colors = []
            for v in values:
                if color_scale == "ticket_volume":
                    low = thresholds.get("low", 2)
                    medium = thresholds.get("medium", 4)
                    if v <= low:
                        bar_colors.append(colors_list.get("low", "#22c55e"))
                    elif v <= medium:
                        bar_colors.append(colors_list.get("medium", "#eab308"))
                    else:
                        bar_colors.append(colors_list.get("high", "#ef4444"))
                elif color_scale == "close_rate":
                    label = list(data.keys())[list(values).index(v)]
                    if label == "1 day(s)":
                        bar_colors.append(colors_list.get("very_good", "#15803d"))
                    elif label == "2 day(s)":
                        bar_colors.append(colors_list.get("good", "#22c55e"))
                    elif label in ["3 day(s)", "4 day(s)"]:
                        bar_colors.append(colors_list.get("poor", "#eab308"))
                    else:
                        bar_colors.append(colors_list.get("very_poor", "#ef4444"))
                else:
                    bar_colors.append(self.chart_colors[0])
        else:
            bar_colors = self.chart_colors[: len(labels)]

        bars = ax.bar(range(len(labels)), values, color=bar_colors)

        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=10)
        if xlabel:
            ax.set_xlabel(xlabel, fontsize=8)
        if ylabel:
            ax.set_ylabel(ylabel, fontsize=8)
        ax.grid(axis="y", alpha=0.3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        plt.tight_layout()

        img = self._fig_to_image(fig, width)
        plt.close(fig)
        return img

    def create_grouped_bar_chart(
        self,
        data: Dict[str, Dict[str, float]],
        title: str,
        width: float = 6,
        height: float = 3.5,
    ) -> Image:
        """Create a grouped bar chart.

        Args:
            data: Dictionary of categories to series data
            title: Chart title
            width: Chart width in inches
            height: Chart height in inches

        Returns:
            ReportLab Image object
        """
        fig, ax = plt.subplots(figsize=(width, height), dpi=100)

        categories = list(data.keys())
        if not categories:
            return self._empty_chart(title, width, height)

        series_names = set()
        for cat_data in data.values():
            series_names.update(cat_data.keys())
        series_names = sorted(series_names)

        x = range(len(categories))
        num_series = len(series_names)
        bar_width = 0.8 / num_series

        for i, series in enumerate(series_names):
            values = [data.get(cat, {}).get(series, 0) for cat in categories]
            offset = (i - num_series / 2 + 0.5) * bar_width
            ax.bar([xi + offset for xi in x], values, bar_width, label=series)

        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha="right", fontsize=8)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=10)
        ax.legend(fontsize=7, loc="upper right")
        ax.grid(axis="y", alpha=0.3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        plt.tight_layout()

        img = self._fig_to_image(fig, width)
        plt.close(fig)
        return img

    def create_line_chart(
        self,
        data: Dict[str, float],
        title: str,
        xlabel: str = "",
        ylabel: str = "",
        width: float = 6,
        height: float = 3.5,
    ) -> Image:
        """Create a line chart.

        Args:
            data: Dictionary of labels to values
            title: Chart title
            xlabel: X-axis label
            ylabel: Y-axis label
            width: Chart width in inches
            height: Chart height in inches

        Returns:
            ReportLab Image object
        """
        fig, ax = plt.subplots(figsize=(width, height), dpi=100)

        labels = list(data.keys())
        values = list(data.values())

        ax.plot(range(len(labels)), values, marker="o", color=self.chart_colors[0], linewidth=2)
        ax.fill_between(range(len(labels)), values, alpha=0.2, color=self.chart_colors[0])

        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=10)
        if xlabel:
            ax.set_xlabel(xlabel, fontsize=8)
        if ylabel:
            ax.set_ylabel(ylabel, fontsize=8)
        ax.grid(alpha=0.3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        plt.tight_layout()

        img = self._fig_to_image(fig, width)
        plt.close(fig)
        return img

    def create_pie_chart(
        self,
        data: Dict[str, float],
        title: str,
        width: float = 4,
        height: float = 3.5,
    ) -> Image:
        """Create a pie chart.

        Args:
            data: Dictionary of labels to values
            title: Chart title
            width: Chart width in inches
            height: Chart height in inches

        Returns:
            ReportLab Image object
        """
        fig, ax = plt.subplots(figsize=(width, height), dpi=100)

        labels = list(data.keys())
        values = list(data.values())

        if not values:
            return self._empty_chart(title, width, height)

        colors_list = self.chart_colors[: len(values)]
        wedges, texts, autotexts = ax.pie(
            values,
            labels=labels,
            autopct="%1.1f%%",
            colors=colors_list,
            startangle=90,
            textprops={"fontsize": 7},
        )

        for autotext in autotexts:
            autotext.set_color("white")
            autotext.set_fontsize(7)
            autotext.set_fontweight("bold")

        ax.set_title(title, fontsize=10, fontweight="bold", pad=10)

        plt.tight_layout()

        img = self._fig_to_image(fig, width)
        plt.close(fig)
        return img

    def create_horizontal_bar_chart(
        self,
        data: Dict[str, float],
        title: str,
        width: float = 6,
        height: float = 4,
    ) -> Image:
        """Create a horizontal bar chart.

        Args:
            data: Dictionary of labels to values
            title: Chart title
            width: Chart width in inches
            height: Chart height in inches

        Returns:
            ReportLab Image object
        """
        fig, ax = plt.subplots(figsize=(width, height), dpi=100)

        labels = list(data.keys())
        values = list(data.values())

        y_pos = range(len(labels))
        colors_list = self.chart_colors[: len(values)]

        ax.barh(y_pos, values, color=colors_list)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=8)
        ax.invert_yaxis()
        ax.set_title(title, fontsize=10, fontweight="bold", pad=10)
        ax.grid(axis="x", alpha=0.3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        plt.tight_layout()

        img = self._fig_to_image(fig, width)
        plt.close(fig)
        return img

    def _fig_to_image(self, fig, width: float) -> Image:
        """Convert matplotlib figure to ReportLab Image.

        Args:
            fig: Matplotlib figure
            width: Target width in inches

        Returns:
            ReportLab Image
        """
        buf = io.BytesIO()
        canvas = FigureCanvas(fig)
        canvas.print_png(buf)
        buf.seek(0)

        img = Image(buf, width=width * inch, height=fig.get_figheight() * inch)
        return img

    def _empty_chart(self, title: str, width: float, height: float) -> Image:
        """Create an empty chart placeholder.

        Args:
            title: Chart title
            width: Chart width
            height: Chart height

        Returns:
            ReportLab Image
        """
        fig, ax = plt.subplots(figsize=(width, height), dpi=100)
        ax.text(0.5, 0.5, "No data available", ha="center", va="center")
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.axis("off")

        img = self._fig_to_image(fig, width)
        plt.close(fig)
        return img


class PDFReportGenerator:
    """Generate PDF reports from helpdesk data."""

    def __init__(
        self,
        data: Any,
        kpis: Dict[str, Any],
        style: Dict[str, Any],
        branding: Dict[str, Any],
        clients: List[Dict[str, str]],
        categories: Dict[str, List[str]],
        i18n: Optional[Any] = None,
        config_dir: Optional[Path] = None,
    ):
        """Initialize report generator.

        Args:
            data: DataLoader instance
            kpis: Dictionary of calculated KPIs
            style: Style configuration
            branding: Branding configuration
            clients: Client list
            categories: Category definitions
            i18n: I18n translation instance
            config_dir: Optional path to config directory
        """
        self.data = data
        self.kpis = kpis
        self.theme = ReportTheme(style, branding)
        self.chart_gen = ChartGenerator(self.theme, config_dir)
        self.clients = clients
        self.categories = categories
        self.i18n = i18n
        self.elements: List[Flowable] = []

    def _t(self, key: str, default: Optional[str] = None) -> str:
        """Get translation for a key.

        Args:
            key: Translation key (dot-separated)
            default: Default value if key not found

        Returns:
            Translated string or default
        """
        if self.i18n is None:
            return default if default else key
        return self.i18n.t(key, default)

    def generate(self, output_path: Union[str, Path]) -> None:
        """Generate the PDF report.

        Args:
            output_path: Path to save the PDF
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        header_height = 0.6 * inch
        footer_height = 0.4 * inch
        
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            topMargin=header_height,
            bottomMargin=footer_height,
            leftMargin=self.theme.style.get("page_margin", 40),
            rightMargin=self.theme.style.get("page_margin", 40),
        )

        self._build_content()

        doc.build(self.elements, onFirstPage=self._cover_page_layout, onLaterPages=self._page_layout)

        logger.info(f"PDF report generated: {output_path}")

    def _cover_page_layout(self, canvas, doc):
        """Apply page layout for cover page (no header, footer only).

        Args:
            canvas: ReportLab canvas
            doc: Document
        """
        style = self.theme.style
        branding = self.theme.branding
        
        canvas.saveState()
        
        page_width = doc.pagesize[0]
        header_height = doc.topMargin
        footer_height = doc.bottomMargin
        
        canvas.setStrokeColor(colors.HexColor(style.get("primary_color", "#1E3A5F")))
        canvas.setLineWidth(1)
        canvas.line(
            doc.leftMargin,
            footer_height + 0.2 * inch,
            page_width - doc.rightMargin,
            footer_height + 0.2 * inch
        )
        
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor(style.get("light_text_color", "#7F8C8D")))
        
        page_num = canvas.getPageNumber()
        footer_text = branding.get("footer_text", "Generated by Helpdesk Report Generator")
        
        canvas.drawString(doc.leftMargin, 0.3 * inch, footer_text)
        
        canvas.setFillColor(colors.HexColor(style.get("secondary_color", "#4A90A4")))
        canvas.drawRightString(
            page_width - doc.rightMargin,
            0.3 * inch,
            f"Page {page_num}"
        )
        
        canvas.restoreState()

    def _page_layout(self, canvas, doc):
        """Apply page layout (header/footer).

        Args:
            canvas: ReportLab canvas
            doc: Document
        """
        style = self.theme.style
        branding = self.theme.branding

        canvas.saveState()

        header_height = 0.6 * inch
        footer_height = 0.4 * inch
        page_width = doc.pagesize[0]
        page_height = doc.pagesize[1]
        
        canvas.setFillColor(colors.HexColor(style.get("primary_color", "#1E3A5F")))
        
        logo_path = branding.get("logo_path")
        if logo_path and Path(logo_path).exists():
            try:
                logo_w = branding.get("logo_width", 80)
                logo_h = branding.get("logo_height", 40)
                canvas.drawImage(
                    str(logo_path),
                    doc.leftMargin,
                    page_height - header_height - 5,
                    width=logo_w,
                    height=logo_h,
                    preserveAspectRatio=True,
                    mask='auto'
                )
            except Exception as e:
                logger.warning(f"Could not load logo: {e}")

        canvas.setFont("Helvetica-Bold", 12)
        report_title = branding.get("report_title", "IT Helpdesk Report")
        canvas.drawRightString(
            page_width - doc.rightMargin,
            page_height - header_height + 10,
            report_title
        )

        canvas.setStrokeColor(colors.HexColor(style.get("primary_color", "#1E3A5F")))
        canvas.setLineWidth(1)
        canvas.line(
            doc.leftMargin,
            header_height,
            page_width - doc.rightMargin,
            header_height
        )

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor(style.get("light_text_color", "#7F8C8D")))

        page_num = canvas.getPageNumber()
        footer_text = branding.get("footer_text", "Generated by Helpdesk Report Generator")
        
        canvas.drawString(doc.leftMargin, 0.3 * inch, footer_text)
        
        canvas.setFillColor(colors.HexColor(style.get("secondary_color", "#4A90A4")))
        canvas.drawRightString(
            page_width - doc.rightMargin,
            0.3 * inch,
            f"Page {page_num}"
        )

        canvas.restoreState()

    def _build_content(self):
        """Build all report content."""
        self._build_cover_page()
        self._build_ticket_volumes_section()
        self._build_category_section()
        self._build_ticket_status_section()
        self._build_outlier_section()
        self._build_agent_performance_section()
        self._build_client_management_section()
        self._build_kpi_summary_section()

    def _build_cover_page(self):
        """Build the cover page."""
        from datetime import datetime
        from reportlab.lib.units import inch
        
        branding = self.theme.branding

        self.elements.append(Spacer(1, 1.5 * inch))

        logo_path = branding.get("logo_path")
        if logo_path and Path(logo_path).exists():
            try:
                logo_w = branding.get("logo_width_cover", 300)
                logo_h = branding.get("logo_height_cover", 150)
                img = Image(str(logo_path), width=logo_w, height=logo_h)
                img.hAlign = 'CENTER'
                self.elements.append(img)
            except Exception as e:
                logger.warning(f"Could not load cover logo: {e}")
                self.elements.append(
                    Paragraph(branding.get("company_name", "Company"), self.theme.styles["ReportTitle"])
                )
        else:
            self.elements.append(
                Paragraph(branding.get("company_name", "Company"), self.theme.styles["ReportTitle"])
            )

        title = branding.get("report_title", "IT Helpdesk Report")
        self.elements.append(Spacer(1, 0.5 * inch))
        self.elements.append(
            Paragraph(title, self.theme.styles["Heading1"])
        )

        self.elements.append(Spacer(1, 0.5 * inch))

        stats = self.data.get_summary_stats()
        date_range = stats.get("date_range", {})
        min_date = date_range.get("min")
        max_date = date_range.get("max")

        if min_date and max_date:
            period_text = f"{self._t('labels.report_period', 'Report Period')}: {min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}"
            self.elements.append(Paragraph(period_text, self.theme.styles["Normal"]))
            
            if max_date:
                self.elements.append(Spacer(1, 0.2 * inch))
                month_text = f"<b>{self._t('labels.month', 'Month')}: {max_date.strftime('%B %Y')}</b>"
                self.elements.append(Paragraph(month_text, self.theme.styles["Normal"]))

        self.elements.append(Spacer(1, 0.3 * inch))

        summary_text = f"""
        <b>{self._t('labels.total_tickets', 'Total Tickets')}:</b> {stats['total_tickets']} | 
        <b>{self._t('labels.open', 'Open')}:</b> {stats['open_tickets']} | 
        <b>{self._t('labels.closed', 'Closed')}:</b> {stats['closed_tickets']}
        """
        self.elements.append(Paragraph(summary_text, self.theme.styles["Normal"]))

        self.elements.append(Spacer(1, 2 * inch))

        generated_by = self._t('labels.generated_by', 'Generated by')
        self.elements.append(
            Paragraph(f"{generated_by}: Helpdesk Report Generator - Responsable Odoo", self.theme.styles["Normal"])
        )

        self.elements.append(PageBreak())

    def _build_ticket_volumes_section(self):
        """Build ticket volumes section."""
        self.elements.append(
            Paragraph(f"IT Helpdesk: {self._t('sections.ticket_volumes', 'Ticket Volumes')}", self.theme.styles["SectionHeading"])
        )

        df = self.data.get_tickets()

        if "created_at" in df.columns:
            df_copy = df.copy()
            df_copy["date"] = df_copy["created_at"].dt.date
            daily_new = df_copy.groupby("date").size().to_dict()

            daily_chart = self.chart_gen.create_bar_chart(
                daily_new,
                self._t('labels.daily_ticket_volume', 'Daily Ticket Volume'),
                self._t('labels.created_on', 'Date'),
                self._t('labels.tickets', 'Tickets'),
                width=6,
                height=3,
                color_scale="ticket_volume",
            )
            self.elements.append(daily_chart)
            
            legend_text = Paragraph(
                "<b>Legend:</b> 1-2 tickets = Low (Green), 3-4 tickets = Medium (Yellow), 5+ tickets = High (Red)",
                self.theme.styles["Normal"]
            )
            self.elements.append(legend_text)
            self.elements.append(Spacer(1, 0.3 * inch))

        closed = len(df[df["is_closed"] == True])
        open_count = len(df[df["state"] != "Closed"])

        summary_data = [
            [self._t('labels.status', 'Status'), self._t('labels.count', 'Count')],
            [self._t('labels.new_tickets', 'New Tickets'), open_count],
            [self._t('labels.closed_tickets', 'Closed Tickets'), closed],
            [self._t('labels.total', 'Total'), len(df)],
        ]

        table = Table(summary_data, colWidths=[3 * inch, 2 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("primary_color")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                ]
            )
        )
        self.elements.append(table)
        self.elements.append(Spacer(1, 0.2 * inch))

        remark = self._t('labels.remark', 'Remark: Data based on the ITS Odoo HelpDesk')
        self.elements.append(
            Paragraph(remark, self.theme.styles["Normal"])
        )

        self.elements.append(PageBreak())

    def _build_category_section(self):
        """Build category distribution section."""
        self.elements.append(
            Paragraph(f"IT Helpdesk: {self._t('sections.ticket_volumes_by_category', 'Ticket Volumes by Category')}", self.theme.styles["SectionHeading"])
        )

        df = self.data.get_tickets()

        def categorize(subject: str) -> str:
            if not subject:
                return "Other"
            subject_upper = str(subject).upper()
            for cat_name, keywords in self.categories.items():
                if any(kw.upper() in subject_upper for kw in keywords):
                    return cat_name
            return "Other"

        df_copy = df.copy()
        df_copy["category"] = df_copy["subject"].apply(categorize)

        category_dist = df_copy.groupby("category").size().to_dict()

        if category_dist:
            pie_chart = self.chart_gen.create_pie_chart(
                category_dist,
                self._t('labels.ticket_distribution', 'Ticket Distribution by Category'),
                width=5,
                height=4,
            )
            self.elements.append(pie_chart)

        self.elements.append(PageBreak())

    def _build_ticket_status_section(self):
        """Build ticket status section with close rate trend and pending analysis."""
        from datetime import datetime
        
        self.elements.append(
            Paragraph(f"IT Helpdesk: {self._t('sections.ticket_status', 'Ticket Status')}", self.theme.styles["SectionHeading"])
        )

        df = self.data.get_tickets()

        self._build_close_rate_trend_chart(df)

        self.elements.append(Spacer(1, 0.3 * inch))

        self._build_pending_status_section(df)

        self.elements.append(Spacer(1, 0.3 * inch))

        self._build_overdue_tickets_table(df)

        self.elements.append(PageBreak())

    def _build_outlier_section(self):
        """Build outlier section to separate outliers from reliable data."""
        
        self.elements.append(
            Paragraph(f"IT Helpdesk: {self._t('sections.outlier_analysis', 'Outlier Analysis')}", self.theme.styles["SectionHeading"])
        )
        
        self.elements.append(
            Paragraph(
                self._t('labels.outlier_description', 'Tickets exceeding thresholds are excluded from reliable KPIs to provide more accurate averages. Thresholds: > 2 business days OR > 16 business hours (8h/day, Mon-Fri)'),
                self.theme.styles["Normal"]
            )
        )
        
        self.elements.append(Spacer(1, 0.2 * inch))
        
        df = self.data.get_tickets()
        
        config = self.data.config
        outlier_config = config.load_kpi_thresholds().get("outlier_thresholds", {}) if config else {}
        threshold_days = outlier_config.get("business_days", 2)
        threshold_hours = outlier_config.get("business_hours", 16)
        
        threshold_business_hours = threshold_days * 8
        
        closed_df = df[df["is_closed"] == True].copy()
        
        if len(closed_df) > 0 and "closed_at" in closed_df.columns and "created_at" in closed_df.columns:
            closed_df = closed_df[
                closed_df["closed_at"].notna() & 
                closed_df["created_at"].notna()
            ]
            
            closed_df["business_hours"] = closed_df.apply(
                lambda row: self._calculate_business_hours_from_dates(row["created_at"], row["closed_at"]),
                axis=1
            )
            
            closed_df["is_outlier"] = (
                (closed_df["hours_spent"] > threshold_hours) | 
                (closed_df["business_hours"] > threshold_business_hours)
            )
            
            outliers = closed_df[closed_df["is_outlier"] == True].sort_values("hours_spent", ascending=True)
            reliable = closed_df[closed_df["is_outlier"] == False]
            
            reliable_age_avg = reliable["business_hours"].mean() if len(reliable) > 0 else 0
            all_age_avg = closed_df["business_hours"].mean() if len(closed_df) > 0 else 0
            
            reliable_hours_avg = reliable["hours_spent"].mean() if len(reliable) > 0 else 0
            all_hours_avg = closed_df["hours_spent"].mean() if len(closed_df) > 0 else 0
            
            comparison_data = [
                [self._t('labels.metric', 'Metric'), self._t('labels.including_outliers', 'Including Outliers'), self._t('labels.excluding_outliers', 'Excluding Outliers'), self._t('labels.difference', 'Difference')],
                [
                    self._t('labels.average_ticket_age', 'Average Ticket Age (hours)'),
                    f"{all_age_avg:.1f}",
                    f"{reliable_age_avg:.1f}",
                    f"{all_age_avg - reliable_age_avg:.1f}"
                ],
                [
                    self._t('labels.average_resolution_time', 'Average Resolution Time (hours)'),
                    f"{all_hours_avg:.1f}",
                    f"{reliable_hours_avg:.1f}",
                    f"{all_hours_avg - reliable_hours_avg:.1f}"
                ],
                [
                    self._t('labels.number_of_tickets', 'Number of Tickets'),
                    f"{len(closed_df)}",
                    f"{len(reliable)}",
                    f"-{len(outliers)}"
                ],
            ]
            
            table = Table(comparison_data, colWidths=[2.2 * inch, 1.8 * inch, 1.8 * inch, 1.2 * inch])
            table.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("primary_color")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ])
            )
            self.elements.append(table)
            
            self.elements.append(Spacer(1, 0.3 * inch))
            
            if len(outliers) > 0:
                self.elements.append(
                    Paragraph(f"{self._t('sections.outlier_tickets', 'Outlier Tickets')} ({len(outliers)})", self.theme.styles["SubHeading"])
                )
                
                table_data = [[
                    self._t('labels.ticket_number', 'Ticket #'), 
                    self._t('labels.created_on', 'Created'), 
                    self._t('labels.closed_on', 'Closed'), 
                    self._t('labels.hours_spent', 'Hours Spent'),
                    self._t('labels.category', 'Category'),
                    self._t('labels.reason', 'Reason')
                ]]
                
                for _, row in outliers.iterrows():
                    ticket_num = str(row.get("ticket_number", "N/A"))[:12]
                    created = row["created_at"].strftime("%Y-%m-%d") if pd.notna(row["created_at"]) else "N/A"
                    closed = row["closed_at"].strftime("%Y-%m-%d") if pd.notna(row["closed_at"]) else "N/A"
                    hours = f"{row.get('hours_spent', 0):.1f}"
                    business_hrs = row.get("business_hours", 0)
                    
                    subject = row.get("subject", "")
                    category = self._categorize_ticket(subject) if subject else "Other"
                    
                    reasons = []
                    if row.get("hours_spent", 0) > threshold_hours:
                        reasons.append(f">{threshold_hours}h")
                    if business_hrs > threshold_business_hours:
                        reasons.append(f">{threshold_days}d")
                    
                    table_data.append([
                        ticket_num, 
                        created, 
                        closed, 
                        hours, 
                        Paragraph(category, self.theme.styles["Normal"]), 
                        ", ".join(reasons)
                    ])
                
                table = Table(table_data, colWidths=[1 * inch, 0.8 * inch, 0.8 * inch, 0.9 * inch, 1.3 * inch, 1 * inch])
                table.setStyle(
                    TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("danger_color")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                    ])
                )
                self.elements.append(table)
            else:
                self.elements.append(
                    Paragraph(self._t('labels.no_outlier_tickets', 'No outlier tickets found.'), self.theme.styles["Normal"])
                )
        
        self.elements.append(PageBreak())

    def _calculate_business_hours_from_dates(self, start, end):
        """Calculate business hours between two datetimes, excluding weekends.
        
        Args:
            start: Start datetime (with time component)
            end: End datetime (with time component)
            
        Returns:
            Number of business hours (Mon-Fri, 8h/day)
        """
        if start is None or end is None:
            return 0
        
        if end <= start:
            return 0
        
        total_hours = 0.0
        current = start
        
        while current < end:
            if current.weekday() < 5:
                hour_limit = min(current + pd.Timedelta(hours=8), end)
                hours = (hour_limit - current).total_seconds() / 3600
                if hours > 0:
                    total_hours += hours
                current = current + pd.Timedelta(days=1)
            else:
                current = current + pd.Timedelta(days=1)
                current = current.replace(hour=0, minute=0, second=0, microsecond=0)
        
        return max(0, total_hours)

    def _categorize_ticket(self, subject: str) -> str:
        """Categorize a ticket based on its subject.
        
        Args:
            subject: Ticket subject
            
        Returns:
            Category name
        """
        if not subject:
            return "Other"
        subject_upper = str(subject).upper()
        for cat_name, keywords in self.categories.items():
            if any(kw.upper() in subject_upper for kw in keywords):
                return cat_name
        return "Other"

    def _build_close_rate_trend_chart(self, df):
        """Build line chart showing close rate trend by days (1-5 days)."""
        import pandas as pd
        
        self.elements.append(
            Paragraph(self._t('sections.close_rate_trend', 'Close Rate Trend (1-5 Days)'), self.theme.styles["SubHeading"])
        )

        closed_df = df[df["is_closed"] == True].copy()
        
        if len(closed_df) == 0:
            self.elements.append(
                Paragraph(self._t('labels.no_closed_tickets', 'No closed tickets to analyze'), self.theme.styles["Normal"])
            )
            return
        
        if "closed_at" not in closed_df.columns or "created_at" not in closed_df.columns:
            self.elements.append(
                Paragraph(self._t('labels.no_valid_dates', 'Missing required date columns'), self.theme.styles["Normal"])
            )
            return
        
        closed_df = closed_df[
            closed_df["closed_at"].notna() & 
            closed_df["created_at"].notna()
        ]
        
        if len(closed_df) == 0:
            self.elements.append(
                Paragraph(self._t('labels.no_valid_dates', 'No tickets with valid dates'), self.theme.styles["Normal"])
            )
            return
        
        closed_df["days_to_close"] = (
            closed_df["closed_at"] - closed_df["created_at"]
        ).dt.total_seconds() / 86400
        
        closed_df["category"] = closed_df["subject"].apply(self._categorize_ticket)
        
        non_change_requests = closed_df[closed_df["category"] != "Change Request"]
        
        if len(non_change_requests) == 0:
            self.elements.append(
                Paragraph(self._t('labels.no_closed_tickets', 'No non-Change Request tickets to analyze'), self.theme.styles["Normal"])
            )
            return
        
        total_closed = len(non_change_requests)
        
        close_rate_by_day = {}
        for day in [1, 2, 3, 4, 5]:
            if day < 5:
                closed_within_day = len(non_change_requests[non_change_requests["days_to_close"] <= day])
                closed_prev_day = len(non_change_requests[non_change_requests["days_to_close"] <= day - 1]) if day > 1 else 0
                rate = ((closed_within_day - closed_prev_day) / total_closed * 100) if total_closed > 0 else 0
                close_rate_by_day[f"{day} day(s)"] = rate
            else:
                closed_5_plus = len(non_change_requests[non_change_requests["days_to_close"] > 4])
                rate = (closed_5_plus / total_closed * 100) if total_closed > 0 else 0
                close_rate_by_day["5+ days"] = rate
        
        bar_chart = self.chart_gen.create_bar_chart(
            close_rate_by_day,
            self._t('labels.cumulative_close_rate', 'Close Rate by Duration (Business Days)'),
            self._t('labels.days_to_close', 'Days to Close'),
            self._t('labels.close_rate', 'Close Rate (%)'),
            width=6,
            height=3.5,
            color_scale="close_rate",
        )
        self.elements.append(bar_chart)
        
        legend_text = Paragraph(
            "<b>Legend:</b> 1 day = Very Good (Dark Green), 2 days = Good (Green), 3-4 days = Poor (Yellow), 5+ days = Very Poor (Red). <i>Change Request tickets are excluded.</i>",
            self.theme.styles["Normal"]
        )
        self.elements.append(legend_text)

    def _build_close_rate_by_hours_chart(self, df):
        """Build line chart showing close rate by hours spent."""
        import pandas as pd
        
        self.elements.append(
            Paragraph("Close Rate by Hours to Close", self.theme.styles["SubHeading"])
        )

        closed_df = df[df["is_closed"] == True].copy()
        
        if len(closed_df) == 0:
            self.elements.append(
                Paragraph(self._t('labels.no_closed_tickets', 'No closed tickets to analyze'), self.theme.styles["Normal"])
            )
            return
        
        closed_df["hours_spent"] = closed_df.get("hours_spent", 0)
        closed_df = closed_df[closed_df["hours_spent"].notna() & (closed_df["hours_spent"] > 0)]
        
        if len(closed_df) == 0:
            self.elements.append(
                Paragraph("No tickets with hours spent data", self.theme.styles["Normal"])
            )
            return
        
        hours_min = closed_df["hours_spent"].min()
        hours_max = closed_df["hours_spent"].max()
        
        if hours_max <= 0:
            self.elements.append(
                Paragraph("No valid hours data for analysis", self.theme.styles["Normal"])
            )
            return
        
        num_buckets = min(10, len(closed_df))
        closed_df["hours_bucket"] = pd.qcut(closed_df["hours_spent"], q=num_buckets, duplicates='drop')
        
        bucket_stats = closed_df.groupby("hours_bucket", observed=True).agg(
            total=("ticket_number", "count"),
            closed=("is_closed", "sum")
        ).reset_index()
        
        bucket_stats["close_rate"] = (bucket_stats["closed"] / bucket_stats["total"] * 100)
        
        bucket_labels = []
        for idx, row in bucket_stats.iterrows():
            bucket = row["hours_bucket"]
            bucket_labels.append(f"{bucket.left:.1f}-{bucket.right:.1f}")
        
        close_rate_data = {label: rate for label, rate in zip(bucket_labels, bucket_stats["close_rate"])}
        
        if close_rate_data:
            line_chart = self.chart_gen.create_line_chart(
                close_rate_data,
                "Close Rate by Hours to Close",
                "Hours Spent",
                "Close Rate (%)",
                width=6,
                height=3.5,
            )
            self.elements.append(line_chart)

        self.elements.append(PageBreak())

    def _build_pending_status_section(self, df):
        """Build pending ticket status by age categories."""
        from datetime import timedelta
        
        self.elements.append(
            Paragraph(self._t('sections.pending_status', 'Ticket Pending Status'), self.theme.styles["SubHeading"])
        )

        now = datetime.now()
        
        open_tickets = df[df["state"] != "Closed"].copy()
        
        if len(open_tickets) == 0:
            self.elements.append(
                Paragraph(self._t('labels.no_data_available', 'No open tickets'), self.theme.styles["Normal"])
            )
            return
        
        open_tickets["days_open"] = (now - open_tickets["created_at"]).dt.total_seconds() / 86400
        
        less_2_days = len(open_tickets[open_tickets["days_open"] < 2])
        between_2_5 = len(open_tickets[(open_tickets["days_open"] >= 2) & (open_tickets["days_open"] <= 5)])
        more_5_days = len(open_tickets[open_tickets["days_open"] > 5])
        
        total_open = len(open_tickets)
        
        less_2_pct = (less_2_days / total_open * 100) if total_open > 0 else 0
        between_2_5_pct = (between_2_5 / total_open * 100) if total_open > 0 else 0
        more_5_pct = (more_5_days / total_open * 100) if total_open > 0 else 0

        pending_data = [
            [self._t('labels.category', 'Category'), self._t('labels.count', 'Count'), self._t('labels.percentage', 'Percentage')],
            [self._t('labels.less_than_2_days', '< 2 days'), less_2_days, f"{less_2_pct:.1f}%"],
            [self._t('labels.between_2_5_days', '2 - 5 days'), between_2_5, f"{between_2_5_pct:.1f}%"],
            [self._t('labels.more_than_5_days', '> 5 days'), more_5_days, f"{more_5_pct:.1f}%"],
        ]

        table = Table(pending_data, colWidths=[2 * inch, 1.5 * inch, 1.5 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("secondary_color")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ]
            )
        )
        self.elements.append(table)

    def _extract_client_from_description(self, description: str) -> str:
        """Extract client name from description text."""
        if not description:
            return ""
        
        description_upper = str(description).upper()
        client_names = [c["code"].upper() for c in self.clients]
        
        for client in client_names:
            if client in description_upper:
                return client
        
        for client in client_names:
            if f"BD {client}" in description_upper or f"{client} " in description_upper:
                return client
        
        return "N/A"

    def _build_overdue_tickets_table(self, df):
        """Build table of open tickets assigned to someone and more than 2 days old."""
        from datetime import timedelta
        
        self.elements.append(
            Paragraph(self._t('sections.open_tickets_overdue', 'Open Tickets > 2 Days (Assigned)'), self.theme.styles["SubHeading"])
        )

        now = datetime.now()
        
        open_tickets = df[df["state"] != "Closed"].copy()
        
        open_tickets["days_open"] = (now - open_tickets["created_at"]).dt.total_seconds() / 86400
        
        assigned_tickets = open_tickets[
            (open_tickets["assignee"].notna()) & 
            (open_tickets["assignee"] != "") &
            (open_tickets["days_open"] > 2)
        ]
        
        if len(assigned_tickets) == 0:
            self.elements.append(
                Paragraph(self._t('labels.no_assigned_tickets', 'No assigned tickets older than 2 days'), self.theme.styles["Normal"])
            )
            return
        
        assigned_tickets = assigned_tickets.sort_values("days_open", ascending=False)
        
        table_data = [[
            self._t('labels.ticket_number', 'Ticket #'), 
            self._t('labels.created_on', 'Created'), 
            self._t('labels.assigned_to', 'Assigned To'), 
            self._t('labels.client', 'Client')
        ]]
        
        for _, row in assigned_tickets.iterrows():
            ticket_num = str(row.get("ticket_number", "N/A"))[:15]
            created_on = row["created_at"].strftime("%Y-%m-%d") if pd.notna(row["created_at"]) else "N/A"
            assignee = str(row.get("assignee", "N/A"))[:20]
            client = self._extract_client_from_description(row.get("description", ""))
            
            table_data.append([ticket_num, created_on, assignee, client])
        
        table = Table(table_data, colWidths=[1.2 * inch, 1.2 * inch, 2 * inch, 1.2 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("danger_color")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ]
            )
        )
        self.elements.append(table)

    def _build_agent_performance_section(self):
        """Build agent performance section."""
        self.elements.append(
            Paragraph(f"IT Helpdesk: {self._t('sections.agent_performance', 'Agent Performance')}", self.theme.styles["SectionHeading"])
        )

        df = self.data.get_tickets()

        agent_stats = (
            df[df["assignee"].notna() & (df["assignee"] != "")]
            .groupby("assignee")
            .agg(
                total_tickets=("ticket_number", "count"),
                total_hours=("hours_spent", "sum"),
                closed=("is_closed", "sum"),
            )
            .reset_index()
        )

        agent_stats = agent_stats.sort_values("total_tickets", ascending=False).head(20)

        if not agent_stats.empty:
            table_data = [[
                self._t('labels.agent', 'Agent'), 
                self._t('labels.tickets', 'Tickets'), 
                self._t('labels.hours', 'Hours'), 
                self._t('labels.closed', 'Closed')
            ]]
            for _, row in agent_stats.iterrows():
                table_data.append([
                    str(row["assignee"])[:25],
                    str(row["total_tickets"]),
                    f"{row['total_hours']:.1f}",
                    str(row["closed"]),
                ])

            table = Table(table_data, colWidths=[2.5 * inch, 1 * inch, 1 * inch, 1 * inch])
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("primary_color")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ]
                )
            )
            self.elements.append(table)

    def _build_client_management_section(self):
        """Build client management section."""
        self.elements.append(
            Paragraph(f"IT Helpdesk: {self._t('sections.client_management', 'Client Management')}", self.theme.styles["SectionHeading"])
        )

        client_names = [c["code"] for c in self.clients]

        metrics = self.data.get_client_metrics(client_names)

        if not metrics.empty:
            metrics = metrics.sort_values("total_tickets", ascending=True)
            
            table_data = [[
                self._t('labels.client_name', 'Client'), 
                self._t('labels.tickets', 'Tickets'), 
                self._t('labels.closed', 'Closed'), 
                self._t('labels.hours', 'Hours')
            ]]
            for _, row in metrics.iterrows():
                table_data.append([
                    str(row["client"]),
                    str(row["total_tickets"]),
                    str(row["closed_tickets"]),
                    f"{row['total_hours']:.1f}",
                ])

            table = Table(table_data, colWidths=[2 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch])
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("primary_color")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ]
                )
            )
            self.elements.append(table)
        else:
            self.elements.append(Paragraph("No client data available", self.theme.styles["Normal"]))

        self.elements.append(PageBreak())

    def _build_kpi_summary_section(self):
        """Build KPI summary section."""
        self.elements.append(
            Paragraph(self._t('sections.kpi_summary', 'KPI Summary'), self.theme.styles["SectionHeading"])
        )

        table_data = [[
            self._t('labels.kpi', 'KPI'), 
            self._t('labels.value', 'Value'), 
            self._t('labels.kpi_category', 'Category')
        ]]

        for name, kpi in self.kpis.items():
            table_data.append([
                kpi.name,
                kpi.format_value(),
                kpi.category.replace("_", " ").title(),
            ])

        table = Table(table_data, colWidths=[2.5 * inch, 2 * inch, 1.5 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), self.theme.get_color("primary_color")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                ]
            )
        )
        self.elements.append(table)
        
        self.elements.append(Spacer(1, 0.3 * inch))
        
        self.elements.append(
            Paragraph(self._t('sections.kpi_descriptions', 'KPI Descriptions'), self.theme.styles["SubHeading"])
        )
        
        for name, kpi in self.kpis.items():
            self.elements.append(
                Paragraph(f"<b>{kpi.name}:</b> {kpi.description}", self.theme.styles["Normal"])
            )
            self.elements.append(Spacer(1, 0.1 * inch))
