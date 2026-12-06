import importlib.util
import sys
import textwrap
import unittest
from pathlib import Path

CHECKER_PATH = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "manage-puente-workflows"
    / "scripts"
    / "check_code_node.py"
)
CHECKER_SPEC = importlib.util.spec_from_file_location("check_code_node", CHECKER_PATH)
checker = importlib.util.module_from_spec(CHECKER_SPEC)
sys.dont_write_bytecode = True
CHECKER_SPEC.loader.exec_module(checker)

ANTIBOT = "core.antibot_browser"
HEADLESS = "core.headless_browser"

VALID_ANTIBOT_SCRIPT = """
import json
import sys

import puente_navegador as navegador
from playwright.sync_api import sync_playwright

url = contexto["datos"]["url"]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(url, wait_until="domcontentloaded")
    tabla = page.locator("table").first
    tabla.wait_for(state="visible")
    filas = [fila.inner_text() for fila in tabla.locator("tr").all()]
    page.wait_for_timeout(4_000)
    page.click("text=Siguiente")
    navegador.revisar(page)
    browser.close()

print(json.dumps({"url": url, "filas": filas}))
"""


def antibot_script(body: str) -> str:
    indented = textwrap.indent(textwrap.dedent(body).strip(), "    ")
    return (
        "import json\n"
        "from playwright.sync_api import sync_playwright\n\n"
        "with sync_playwright() as p:\n"
        "    browser = p.chromium.launch()\n"
        "    page = browser.new_page()\n"
        f"{indented}\n"
        "    browser.close()\n\n"
        "print(json.dumps({}))\n"
    )


def findings(source: str, node_id: str = ANTIBOT) -> tuple[list[str], list[str]]:
    return checker.check(source, node_id)


class AntibotBrowserErrorsTest(unittest.TestCase):
    def test_standard_pattern_has_no_findings(self) -> None:
        self.assertEqual(findings(VALID_ANTIBOT_SCRIPT), ([], []))

    def test_rejects_http_libraries(self) -> None:
        for statement in (
            "import requests",
            "import urllib.request",
            "from urllib3 import PoolManager",
            "import httpx",
            "import aiohttp",
            "import http.client",
            "from http import client",
        ):
            with self.subTest(statement=statement):
                errors, _ = findings(statement + "\n" + VALID_ANTIBOT_SCRIPT)
                self.assertTrue(any("cannot import" in error for error in errors))

    def test_rejects_async_playwright(self) -> None:
        source = (
            "import asyncio\n"
            "from playwright.async_api import async_playwright\n\n"
            "async def main():\n"
            "    async with async_playwright() as p:\n"
            "        browser = await p.chromium.launch()\n\n"
            "asyncio.run(main())\n"
        )
        errors, _ = findings(source)
        self.assertTrue(any("async_playwright" in error for error in errors))
        self.assertIn("Open the browser with `with sync_playwright() as p:`.", errors)

    def test_rejects_expect_download(self) -> None:
        errors, _ = findings(
            antibot_script(
                """
                with page.expect_download() as descarga:
                    page.click("text=Descargar")
                """
            )
        )
        self.assertTrue(any("expect_download" in error for error in errors))

    def test_rejects_other_browser_types(self) -> None:
        for browser_type in ("firefox", "webkit"):
            with self.subTest(browser_type=browser_type):
                source = VALID_ANTIBOT_SCRIPT.replace("p.chromium", f"p.{browser_type}")
                errors, _ = findings(source)
                self.assertTrue(any("only uses Chromium" in error for error in errors))

    def test_rejects_request_context_calls(self) -> None:
        for call in ('page.request.get("https://example.com/a.pdf")', 'page.context.request.fetch(url)'):
            with self.subTest(call=call):
                errors, _ = findings(antibot_script(f"url = 'x'\n{call}"))
                self.assertTrue(any("page.request" in error for error in errors))

    def test_requires_a_real_sync_playwright_block(self) -> None:
        commented = "# with sync_playwright() as p:\n" + VALID_ANTIBOT_SCRIPT.replace(
            "with sync_playwright() as p:", "if True:\n    p = sync_playwright().start()\nif True:"
        )
        errors, _ = findings(commented)
        self.assertIn("Open the browser with `with sync_playwright() as p:`.", errors)


class AntibotBrowserWarningsTest(unittest.TestCase):
    def test_warns_about_ignored_browser_options(self) -> None:
        errors, warnings = findings(
            antibot_script(
                """
                context = browser.new_context(locale="es-CL", viewport={"width": 1280, "height": 800})
                context.set_extra_http_headers({"X-Test": "1"})
                """
            )
        )
        self.assertEqual(errors, [])
        self.assertTrue(any("locale, viewport" in warning for warning in warnings))
        self.assertTrue(any("set_extra_http_headers" in warning for warning in warnings))

    def test_warns_about_click_without_revisar(self) -> None:
        errors, warnings = findings(antibot_script('page.goto("https://example.com")\npage.click("text=Siguiente")'))
        self.assertEqual(errors, [])
        self.assertTrue(any("navegador.revisar" in warning for warning in warnings))

    def test_warns_about_evaluate_before_last_navigation(self) -> None:
        errors, warnings = findings(
            antibot_script(
                """
                page.goto("https://example.com")
                enlaces = page.evaluate("() => location.href")
                page.goto("https://example.com/2")
                """
            )
        )
        self.assertEqual(errors, [])
        self.assertTrue(any("evaluate counts as an action" in warning for warning in warnings))

    def test_does_not_warn_about_evaluate_after_last_navigation(self) -> None:
        _, warnings = findings(
            antibot_script(
                """
                page.goto("https://example.com")
                titulo = page.evaluate("() => document.title")
                """
            )
        )
        self.assertFalse(any("evaluate" in warning for warning in warnings))

    def test_warns_about_packages_outside_the_antibot_set(self) -> None:
        _, warnings = findings("from bs4 import BeautifulSoup\n" + VALID_ANTIBOT_SCRIPT)
        self.assertTrue(any("bs4" in warning for warning in warnings))


class HeadlessBrowserUnchangedTest(unittest.TestCase):
    def test_headless_still_accepts_async_playwright_and_requests(self) -> None:
        source = (
            "import asyncio\n"
            "import json\n"
            "import requests\n"
            "from playwright.async_api import async_playwright\n\n"
            "async def main():\n"
            "    async with async_playwright() as p:\n"
            "        browser = await p.chromium.launch()\n"
            "        await browser.close()\n\n"
            "asyncio.run(main())\n"
            "print(json.dumps({}))\n"
        )
        self.assertEqual(findings(source, HEADLESS), ([], []))

    def test_headless_requires_a_playwright_context(self) -> None:
        errors, _ = findings("import json\nprint(json.dumps({}))\n", HEADLESS)
        self.assertEqual(len(errors), 1)

    def test_antibot_checks_do_not_apply_to_python_nodes(self) -> None:
        self.assertEqual(findings("import requests\nprint(1)\n", "core.python_code"), ([], []))


if __name__ == "__main__":
    unittest.main()
