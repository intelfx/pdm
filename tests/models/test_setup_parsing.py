import sys

import pytest

from pdm.models.in_process import parse_setup_py
from pdm.models.setup import Setup


@pytest.mark.parametrize(
    "content, result",
    [
        (
            """[metadata]
name = foo
version = 0.1.0
""",
            Setup("foo", "0.1.0"),
        ),
        (
            """[metadata]
name = foo
version = attr:foo.__version__
""",
            Setup("foo", "0.0.0"),
        ),
        (
            """[metadata]
name = foo
version = 0.1.0

[options]
python_requires = >=3.6
install_requires =
    click
    requests
[options.extras_require]
tui =
    rich
""",
            Setup("foo", "0.1.0", ["click", "requests"], {"tui": ["rich"]}, ">=3.6"),
        ),
    ],
)
def test_parse_setup_cfg(content, result, tmp_path):
    tmp_path.joinpath("setup.cfg").write_text(content)
    assert Setup.from_directory(tmp_path) == result


@pytest.mark.parametrize(
    "content,result",
    [
        (
            """from setuptools import setup

setup(name="foo", version="0.1.0")
""",
            Setup("foo", "0.1.0"),
        ),
        (
            """import setuptools

setuptools.setup(name="foo", version="0.1.0")
""",
            Setup("foo", "0.1.0"),
        ),
        (
            """from setuptools import setup

kwargs = {"name": "foo", "version": "0.1.0"}
setup(**kwargs)
""",
            Setup("foo", "0.1.0"),
        ),
        (
            """from setuptools import setup
name = 'foo'
setup(name=name, version="0.1.0")
""",
            Setup("foo", "0.1.0"),
        ),
        (
            """from setuptools import setup

setup(name="foo", version="0.1.0", install_requires=['click', 'requests'],
      python_requires='>=3.6', extras_require={'tui': ['rich']})
""",
            Setup("foo", "0.1.0", ["click", "requests"], {"tui": ["rich"]}, ">=3.6"),
        ),
        (
            """from pathlib import Path
from setuptools import setup

version = Path('__version__.py').read_text().strip()

setup(name="foo", version=version)
""",
            Setup("foo", "0.0.0"),
        ),
    ],
)
def test_parse_setup_py(content, result, tmp_path):
    tmp_path.joinpath("setup.py").write_text(content)
    assert Setup.from_directory(tmp_path) == result


def test_parse_pyproject_toml(tmp_path):
    content = """[project]
name = "foo"
version = "0.1.0"
requires-python = ">=3.6"
dependencies = ["click", "requests"]

[project.optional-dependencies]
tui = ["rich"]
"""
    tmp_path.joinpath("pyproject.toml").write_text(content)
    result = Setup("foo", "0.1.0", ["click", "requests"], {"tui": ["rich"]}, ">=3.6")
    assert Setup.from_directory(tmp_path) == result


@pytest.mark.parametrize(
    "version, expected",
    [
        ("0.1.0", "0.1.0"),
        ("attr: foo.__version__", None),
        ("attr:foo.__version__", None),
        ("file: VERSION", None),
    ],
)
def test_in_process_parse_setup_cfg_version(version, expected, tmp_path):
    tmp_path.joinpath("setup.cfg").write_text(f"[metadata]\nname = foo\nversion = {version}\n")
    assert parse_setup_py(sys.executable, str(tmp_path)).get("version") == expected


@pytest.mark.parametrize(
    "setup_requires, expected",
    [
        ('["setuptools_scm", "wheel"]', ["setuptools_scm", "wheel"]),
        ('"setuptools_scm"', ["setuptools_scm"]),
        ('"""\n    setuptools_scm\n    # comment\n    wheel\n"""', ["setuptools_scm", "wheel"]),
    ],
)
def test_in_process_parse_setup_py_setup_requires(setup_requires, expected, tmp_path):
    pytest.importorskip("setuptools")
    tmp_path.joinpath("setup.py").write_text(
        f"from setuptools import setup\n\nsetup(name='foo', setup_requires={setup_requires})\n"
    )
    assert parse_setup_py(sys.executable, str(tmp_path))["setup_requires"] == expected
