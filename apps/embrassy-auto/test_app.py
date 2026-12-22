import unittest, threading, functools
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
class MobilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/"
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()
    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); cls.server.shutdown(); cls.server.server_close()
    def test_mobile_workflow(self):
        page = self.browser.new_page(viewport={"width":390,"height":844}, accept_downloads=True)
        errors=[]; page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(self.url)
        self.assertEqual(page.locator("#cards article").count(), 5)
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.locator("#lang").click()
        self.assertEqual(page.locator("html").get_attribute("lang"), "pt-BR")
        page.locator("#lang").click()
        page.locator("nav [data-go=explore]").click()
        page.locator("#filters button").nth(2).click()
        self.assertEqual(page.locator("#examples article").count(),1)
        page.locator("#examples button").click()
        self.assertEqual(page.locator("#service").input_value(),"flex")
        page.locator("#age").select_option("18–20")
        self.assertIn("18–20",page.locator("#eligibility").inner_text())
        page.locator("#planForm button[type=submit]").click()
        self.assertIn("saved",page.locator("#planStatus").inner_text())
        page.locator("nav [data-go=operator]").click()
        self.assertEqual(page.locator("#planCount").inner_text(),"1")
        page.locator("#gates input").first.check()
        self.assertEqual(page.locator("#gateCount").inner_text(),"1/6")
        page.reload()
        self.assertEqual(page.locator("#planCount").inner_text(),"1")
        self.assertEqual(page.locator("#gateCount").inner_text(),"1/6")
        with page.expect_download() as info: page.locator("#export").click()
        self.assertEqual(info.value.suggested_filename,"embrassy-auto-plans.json")
        page.once("dialog",lambda d:d.accept())
        page.locator("#clear").click()
        self.assertEqual(page.locator("#planCount").inner_text(),"0")
        self.assertEqual(errors,[])
        page.close()
    def test_calculator(self):
        page=self.browser.new_page(); page.goto(self.url+"#cost")
        self.assertIn("£242.00",page.locator("#results").inner_text())
        page.locator("#price").fill("10000"); page.locator("#deposit").fill("0")
        page.locator("#rate").fill("0"); page.locator("#months").fill("10")
        self.assertIn("£1,000.00",page.locator("#results").inner_text())
        page.locator("#deposit").fill("10001")
        self.assertIn("deposit cannot exceed",page.locator("#calcError").inner_text())
        self.assertEqual(page.locator("#results .metric").count(),0)
        page.close()
if __name__=="__main__":unittest.main()
