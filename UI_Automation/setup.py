#!/usr/bin/env python3
"""
Setup script for Recruiterflow UI Automation Framework
"""

from setuptools import setup, find_packages
import os

# Read the README file
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# Read requirements
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="recruiterflow-ui-automation",
    version="2.0.0",
    author="Recruiterflow QA Team",
    author_email="qa@recruiterflow.com",
    description="Modern UI automation framework for Recruiterflow application testing",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/recruiterflow/ui-automation",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Testing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "black>=23.0.0",
            "flake8>=6.0.0",
            "isort>=5.12.0",
            "mypy>=1.7.0",
        ],
        "docs": [
            "mkdocs>=1.5.0",
            "mkdocs-material>=9.4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "rf-test=tests.e2e.test_main_workflow:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.ini", "*.yaml", "*.yml", "*.json"],
    },
    project_urls={
        "Bug Reports": "https://github.com/recruiterflow/ui-automation/issues",
        "Source": "https://github.com/recruiterflow/ui-automation",
        "Documentation": "https://docs.recruiterflow.com/automation",
    },
)
