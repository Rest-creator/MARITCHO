"""Keeps the module boundaries from ADR-007 and ADR-015 in place.

Reads the source rather than importing it, so a broken rule names the file.
"""

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "app"
APPS = sorted(path.name for path in (APP / "apps").iterdir() if (path / "__init__.py").exists())


def _imports(folder: Path) -> Iterator[tuple[str, str]]:
    for path in sorted(folder.rglob("*.py")):
        where = path.relative_to(APP).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module:
                yield where, node.module
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    yield where, alias.name


def _breaking(folder: Path, *forbidden: str) -> list[str]:
    return [
        f"{where} imports {module}"
        for where, module in _imports(folder)
        if any(module == name or module.startswith(f"{name}.") for name in forbidden)
    ]


@pytest.mark.parametrize("name", APPS)
def test_every_app_has_the_three_layers(name):
    for layer in ("domain", "infrastructure", "interface_adapters"):
        assert (APP / "apps" / name / layer / "__init__.py").exists()


@pytest.mark.parametrize("name", APPS)
def test_business_rules_know_nothing_about_storage_or_web_routes(name):
    domain = APP / "apps" / name / "domain"
    outer = [
        f"app.apps.{other}.{layer}"
        for other in APPS
        for layer in ("infrastructure", "interface_adapters")
    ]
    assert _breaking(domain, "sqlalchemy", "app.api", *outer) == []


@pytest.mark.parametrize("name", APPS)
def test_storage_knows_nothing_about_web_routes(name):
    storage = APP / "apps" / name / "infrastructure"
    assert (
        _breaking(
            storage,
            "fastapi",
            "app.api",
            *(f"app.apps.{other}.interface_adapters" for other in APPS),
        )
        == []
    )


@pytest.mark.parametrize("name", [name for name in APPS if name != "admin"])
def test_customer_modules_never_depend_on_the_admin_side(name):
    assert _breaking(APP / "apps" / name, "app.apps.admin") == []


def test_shared_code_depends_on_no_app():
    assert _breaking(APP / "shared_kernel", "app.apps", "app.api") == []
    assert _breaking(APP / "core", "app.apps", "app.api") == []


def test_staff_routes_are_only_wired_into_the_staff_api():
    customer = (APP / "api" / "customer.py").read_text(encoding="utf-8")
    assert "ops_router" not in customer
    assert "app.apps.admin" not in customer


async def test_every_staff_route_refuses_everyone_else(client, buyer, worker):
    from app.main import app
    from tests.conftest import auth_headers

    some_id = "00000000-0000-0000-0000-000000000000"
    checked = 0
    for path, methods in app.openapi()["paths"].items():
        if not path.startswith(("/ops", "/admin")):
            continue
        parts = [some_id if part.startswith("{") else part for part in path.split("/")]
        for method in methods:
            for person in (buyer, worker):
                response = await client.request(
                    method, "/".join(parts), headers=auth_headers(person)
                )
                assert response.status_code == 403, f"{method} {path}"
                checked += 1
    assert checked > 20
