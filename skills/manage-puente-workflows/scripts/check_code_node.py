#!/usr/bin/env python3
"""Check a workflow code node script before it is saved."""

from __future__ import annotations

import argparse
import ast
import io
import re
import sys
import tokenize
from pathlib import Path

HEADLESS_BROWSER_NODE_ID = "core.headless_browser"
ANTIBOT_BROWSER_NODE_ID = "core.antibot_browser"
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"xox[abposr]-[A-Za-z0-9-]{10,}"),
    re.compile(r"password\s*=\s*[\"']", re.IGNORECASE),
)
BROWSER_PACKAGES = {"playwright", "requests", "bs4", "lxml"}
UNAVAILABLE_BROWSER_PACKAGES = {"psycopg2", "pandas", "numpy", "selenium"}
ANTIBOT_PACKAGES = {"playwright", "puente_navegador"}
STANDARD_LIBRARY_MODULES = frozenset(getattr(sys, "stdlib_module_names", ()))
OUTSIDE_BROWSER_HTTP_MODULES = {"requests", "urllib", "urllib3", "httpx", "aiohttp"}
OUTSIDE_BROWSER_HTTP_SUBMODULES = {"http.client"}
UNSUPPORTED_BROWSER_TYPES = {"firefox", "webkit"}
REQUEST_METHODS = {"get", "post", "put", "patch", "delete", "head", "fetch"}
BROWSER_OPENING_METHODS = {"launch", "launch_persistent_context", "new_context", "new_page"}
IGNORED_BROWSER_OPTIONS = {
    "user_agent",
    "extra_http_headers",
    "locale",
    "timezone_id",
    "viewport",
}
EVALUATE_METHODS = {"evaluate", "evaluate_all", "evaluate_handle"}
NAVIGATION_METHODS = {"goto", "reload"}


def stdout_prints(tree: ast.AST) -> int:
    count = 0
    for node in ast.walk(tree):
        is_print = (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        )
        if is_print and not any(keyword.arg == "file" for keyword in node.keywords):
            count += 1
    return count


def imported_modules(tree: ast.AST) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    return modules


def has_references_in_code(source: str) -> bool:
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    return any(
        "{{" in token.string for token in tokens if token.type != tokenize.COMMENT
    )


def uses_playwright_context(source: str) -> bool:
    return "sync_playwright()" in source or "async_playwright()" in source


def called_name(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def calls(tree: ast.AST) -> list[ast.Call]:
    return [node for node in ast.walk(tree) if isinstance(node, ast.Call)]


def call_lines(tree: ast.AST, names: set[str]) -> list[int]:
    return [call.lineno for call in calls(tree) if called_name(call) in names]


def attribute_names(tree: ast.AST) -> set[str]:
    return {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}


def used_names(tree: ast.AST) -> set[str]:
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update(alias.name.split(".")[-1] for alias in node.names)
    return names | attribute_names(tree)


def imported_module_paths(tree: ast.AST) -> set[str]:
    paths: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            paths.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            paths.add(node.module)
            paths.update(f"{node.module}.{alias.name}" for alias in node.names)
    return paths


def outside_browser_http_imports(tree: ast.AST) -> set[str]:
    top_level = imported_modules(tree) & OUTSIDE_BROWSER_HTTP_MODULES
    submodules = imported_module_paths(tree) & OUTSIDE_BROWSER_HTTP_SUBMODULES
    return top_level | submodules


def opens_sync_playwright_with_block(tree: ast.AST) -> bool:
    return any(
        isinstance(item.context_expr, ast.Call)
        and called_name(item.context_expr) == "sync_playwright"
        for node in ast.walk(tree)
        if isinstance(node, ast.With)
        for item in node.items
    )


def unlisted_antibot_imports(tree: ast.AST) -> set[str]:
    modules = imported_modules(tree) - ANTIBOT_PACKAGES - OUTSIDE_BROWSER_HTTP_MODULES
    has_standard_library_list = bool(STANDARD_LIBRARY_MODULES)
    if has_standard_library_list:
        return modules - STANDARD_LIBRARY_MODULES
    return modules & (UNAVAILABLE_BROWSER_PACKAGES | BROWSER_PACKAGES)


def has_request_context_call(tree: ast.AST) -> bool:
    for call in calls(tree):
        function = call.func
        is_request_call = (
            isinstance(function, ast.Attribute)
            and function.attr in REQUEST_METHODS
            and isinstance(function.value, ast.Attribute)
            and function.value.attr == "request"
        )
        if is_request_call:
            return True
    return False


def ignored_browser_options(tree: ast.AST) -> set[str]:
    options: set[str] = set()
    for call in calls(tree):
        if called_name(call) in BROWSER_OPENING_METHODS:
            options.update(
                keyword.arg
                for keyword in call.keywords
                if keyword.arg in IGNORED_BROWSER_OPTIONS
            )
    return options


def antibot_findings(tree: ast.AST) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    http_imports = outside_browser_http_imports(tree)
    if http_imports:
        errors.append(
            "Headless antibot scripts cannot import "
            + ", ".join(sorted(http_imports))
            + ": those requests leave from another IP that the site can block. "
            "Use an HTTP node for APIs, or click the site's download button."
        )
    if "async_playwright" in used_names(tree):
        errors.append(
            "Headless antibot needs the synchronous API: use "
            "`with sync_playwright() as p:` instead of async_playwright. "
            "With the async API the node does not check blocks or captchas."
        )
    attributes = attribute_names(tree)
    if "expect_download" in attributes:
        errors.append(
            "Do not use expect_download in Headless antibot. Click the download "
            "button and wait a few seconds; the file arrives in "
            "archivos_descargados."
        )
    unsupported_browsers = attributes & UNSUPPORTED_BROWSER_TYPES
    if unsupported_browsers:
        errors.append(
            "Headless antibot only uses Chromium: replace p."
            + " and p.".join(sorted(unsupported_browsers))
            + " with p.chromium."
        )
    if has_request_context_call(tree):
        errors.append(
            "page.request and context.request leave from the sandbox IP, not "
            "the remote browser. Click the site's download button instead."
        )
    if not opens_sync_playwright_with_block(tree):
        errors.append("Open the browser with `with sync_playwright() as p:`.")
    extra_modules = unlisted_antibot_imports(tree)
    if extra_modules:
        warnings.append(
            "Headless antibot scripts use only playwright, puente_navegador and "
            "the Python standard library. Also imported: "
            + ", ".join(sorted(extra_modules))
            + "."
        )
    ignored_options = sorted(ignored_browser_options(tree))
    if ignored_options:
        warnings.append(
            "The remote browser ignores these launch, new_context or new_page "
            "options: " + ", ".join(ignored_options) + ". Remove them."
        )
    if "set_extra_http_headers" in attributes:
        warnings.append(
            "Do not change headers in Headless antibot: remove "
            "set_extra_http_headers."
        )
    clicks = call_lines(tree, {"click"})
    revisions = call_lines(tree, {"revisar"})
    clicks_without_revision = bool(clicks) and not revisions
    if clicks_without_revision:
        warnings.append(
            "The script clicks but never calls navegador.revisar(page). Call it "
            "right after a click that opens another page."
        )
    evaluate_lines = call_lines(tree, EVALUATE_METHODS)
    navigation_lines = call_lines(tree, NAVIGATION_METHODS)
    evaluates_before_last_navigation = bool(evaluate_lines and navigation_lines) and (
        min(evaluate_lines) < max(navigation_lines)
    )
    if evaluates_before_last_navigation:
        warnings.append(
            "evaluate counts as an action. A block after it is not retried with "
            "a new session. Read with inner_text, get_attribute or locator.all() "
            "before the last goto or reload."
        )
    return errors, warnings


def check(source: str, node_id: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [f"Syntax error on line {error.lineno}: {error.msg}"], []
    if stdout_prints(tree) > 1:
        warnings.append(
            "More than one print() writes to stdout. Print only the final JSON; "
            "send debugging output to stderr with file=sys.stderr."
        )
    if has_references_in_code(source):
        warnings.append(
            "The script contains {{ }}. Read other nodes through contexto[...] "
            "instead of references inside code."
        )
    if any(pattern.search(source) for pattern in SECRET_PATTERNS):
        errors.append(
            "The script looks like it contains a credential. Remove it before saving."
        )
    is_headless_browser_node = node_id == HEADLESS_BROWSER_NODE_ID
    is_antibot_browser_node = node_id == ANTIBOT_BROWSER_NODE_ID
    if is_headless_browser_node:
        unavailable = imported_modules(tree) & UNAVAILABLE_BROWSER_PACKAGES
        if unavailable:
            warnings.append(
                "The headless browser template does not include: "
                + ", ".join(sorted(unavailable))
                + f". Available packages: {', '.join(sorted(BROWSER_PACKAGES))}."
            )
        if not uses_playwright_context(source):
            errors.append(
                "Open the browser with `with sync_playwright() as p:` or "
                "`async with async_playwright() as p:`."
            )
    if is_antibot_browser_node:
        antibot_errors, antibot_warnings = antibot_findings(tree)
        errors.extend(antibot_errors)
        warnings.extend(antibot_warnings)
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path, help="File with the node script")
    parser.add_argument("--node-id", required=True, help="Catalog node_id")
    arguments = parser.parse_args()
    errors, warnings = check(
        arguments.script.read_text(encoding="utf-8"), arguments.node_id
    )
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
