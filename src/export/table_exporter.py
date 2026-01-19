"""Table exporter for converting tables to various formats."""

import logging
from typing import Optional
import pandas as pd

from src.models.table import TableStructure

logger = logging.getLogger(__name__)


class TableExporter:
    """Export tables to DataFrame, Excel, and CSV formats."""

    def __init__(self, **kwargs):
        """
        Initialize table exporter.

        Args:
            **kwargs: Additional configuration options
        """
        self.config = kwargs

    def to_dataframe(self, table: TableStructure) -> pd.DataFrame:
        """
        Convert table to pandas DataFrame.

        Args:
            table: Table to convert

        Returns:
            pd.DataFrame: Table as DataFrame
        """
        if not table.rows:
            return pd.DataFrame()

        # Get 2D array representation
        data = table.to_2d_array()

        # Check if first row is header
        headers = table.get_headers()

        if headers and len(data) > 1:
            # Use headers and skip first row
            df = pd.DataFrame(data[1:], columns=headers)
        else:
            # No headers, use numeric columns
            df = pd.DataFrame(data)

        logger.debug(f"Converted table to DataFrame: {df.shape}")
        return df

    def to_excel(self, table: TableStructure, output_path: str, sheet_name: str = 'Sheet1') -> str:
        """
        Export table to Excel file.

        Args:
            table: Table to export
            output_path: Path to output Excel file
            sheet_name: Name of Excel sheet

        Returns:
            str: Path to the exported file
        """
        df = self.to_dataframe(table)

        # Export to Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)

            # Get workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets[sheet_name]

            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter

                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass

                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width

        logger.info(f"Exported table to Excel: {output_path}")
        return output_path

    def to_csv(self, table: TableStructure, output_path: str) -> str:
        """
        Export table to CSV file.

        Args:
            table: Table to export
            output_path: Path to output CSV file

        Returns:
            str: Path to the exported file
        """
        df = self.to_dataframe(table)

        # Export to CSV
        df.to_csv(output_path, index=False, encoding='utf-8')

        logger.info(f"Exported table to CSV: {output_path}")
        return output_path

    def to_markdown(self, table: TableStructure) -> str:
        """
        Convert table to Markdown format.

        Args:
            table: Table to convert

        Returns:
            str: Markdown table string
        """
        df = self.to_dataframe(table)
        return df.to_markdown(index=False)

    def to_html(self, table: TableStructure, include_style: bool = True) -> str:
        """
        Convert table to HTML.

        Args:
            table: Table to convert
            include_style: Whether to include CSS styling

        Returns:
            str: HTML table string
        """
        df = self.to_dataframe(table)

        if include_style:
            style = """
            <style>
                table { border-collapse: collapse; width: 100%; }
                th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; font-weight: bold; }
                tr:nth-child(even) { background-color: #f9f9f9; }
            </style>
            """
            return style + df.to_html(index=False)
        else:
            return df.to_html(index=False)
