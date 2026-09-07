import ast
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "src" / "biwenger_advisor"
FORBIDDEN_IMPORTS = {
    "aiohttp",
    "anthropic",
    "biwenger_mcp",
    "httpx",
    "langchain",
    "langgraph",
    "mcp",
    "openai",
    "requests",
    "socket",
    "subprocess",
    "urllib",
    "websockets",
}


def test_runtime_dependency_is_only_pydantic():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]

    assert project["dependencies"] == ["pydantic>=2.11,<3"]


def test_advisor_source_has_no_provider_mcp_or_biwenger_client_imports():
    violations = []
    for path in SOURCE.rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                if name.split(".", 1)[0] in FORBIDDEN_IMPORTS:
                    violations.append(f"{path.relative_to(ROOT)}:{node.lineno}:{name}")

    assert violations == []


def test_advisor_source_does_not_read_model_api_keys():
    source = "\n".join(path.read_text() for path in SOURCE.rglob("*.py"))

    assert "OPENAI_API_KEY" not in source
    assert "ANTHROPIC_API_KEY" not in source


def test_root_mcp_builder_does_not_package_the_advisor_distribution():
    builder = (ROOT.parent / "scripts" / "build_mcpb.py").read_text()

    assert 'ROOT / "advisor"' not in builder
    assert '"advisor/' not in builder
