import os
import re
from setuptools import setup

VERSION = "5.15.1"
REPO_URL = "http://github.com/otto-torino/django-baton"


def absolute_links(markdown: str, version: str) -> str:
    """The README for PyPI: its relative links and images point at the files of
    the tag of this version on GitHub, as PyPI does not serve them. GitHub keeps
    reading the README as it is."""

    def replace(match: re.Match[str]) -> str:
        bang, text, path = match.group(1), match.group(2), match.group(3)
        base = (
            f"https://raw.githubusercontent.com/otto-torino/django-baton/{version}"
            if bang
            else f"https://github.com/otto-torino/django-baton/blob/{version}"
        )
        return f"{bang}[{text}]({base}/{path})"

    # [text](path) and ![alt](path), not the absolute addresses nor the anchors
    return re.sub(r"(!?)\[([^\]]*)\]\((?!https?:|mailto:|#|/)([^)\s]+)\)", replace, markdown)


with open(os.path.join(os.path.dirname(__file__), "README.md"), encoding="utf-8") as readme:
    README = absolute_links(readme.read(), VERSION)

# allow setup.py to be run from any path
os.chdir(os.path.normpath(os.path.join(os.path.abspath(__file__), os.pardir)))

setup(
    name="django-baton",
    version=VERSION,
    packages=["baton", "baton.autodiscover", "baton.templatetags"],
    include_package_data=True,
    package_data={"baton": ["py.typed"]},
    zip_safe=False,
    license="MIT License",
    description="A cool, modern and responsive django admin application",
    long_description=README,
    long_description_content_type="text/markdown",
    url=REPO_URL,
    author="abidibo",
    author_email="abidibo@gmail.com",
    install_requires=[
        "requests",
    ],
    python_requires=">=3.10",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Environment :: Web Environment",
        "Framework :: Django",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Framework :: Django :: 4.2",
        "Framework :: Django :: 5.0",
        "Framework :: Django :: 5.1",
        "Framework :: Django :: 5.2",
        "Framework :: Django :: 6.0",
        "Framework :: Django :: 6.1",
        "Topic :: Software Development",
        "Topic :: Software Development :: User Interfaces",
        "Typing :: Typed",
    ],
    project_urls={
        "Documentation": "https://django-baton.readthedocs.io/en/latest/",
        "Demo": "https://django-baton.sqrt64.it/admin",
        "Source": REPO_URL,
        "Tracker": REPO_URL + "/issues",
    },
)
