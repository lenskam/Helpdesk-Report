from setuptools import setup, find_packages

setup(
    name="helpdesk-report",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "pandas>=2.0.0",
        "reportlab>=4.0.0",
        "matplotlib>=3.7.0",
        "click>=8.0.0",
        "pyyaml>=6.0.0",
        "python-dateutil>=2.8.0",
    ],
    entry_points={
        "console_scripts": [
            "helpdesk-report=helpdesk_report.main:cli",
        ],
    },
    python_requires=">=3.9",
)