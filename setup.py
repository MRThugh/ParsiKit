from pathlib import Path
from setuptools import setup, find_packages

README = Path(__file__).parent / "README.md"

setup(
    name="parsikit",
    version="3.3.4",
    author="Ali Kamrani",
    author_email="kamrani.exe@gmail.com",
    description="A production-grade pure Python library for Persian and regional data infrastructure.",
    long_description=README.read_text(encoding="utf-8") if README.exists() else "",
    long_description_content_type="text/markdown",
    url="https://github.com/MRThugh/ParsiKit",
    project_urls={
        "Documentation": "https://mrthugh.github.io/parsikit-website/",
        "Repository": "https://github.com/MRThugh/ParsiKit",
        "Issues": "https://github.com/MRThugh/ParsiKit/issues",
    },
    license="MIT",
    packages=find_packages(exclude=["tests*", "docs*", "examples*"]),
    include_package_data=True,
    package_data={
        "parsikit": [
            "calendar/datasets/*.json",
            "calendar/datasets/*/*.json",
            "calendar/locales/*.json",
        ]
    },
    python_requires=">=3.10",
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Natural Language :: Persian",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)