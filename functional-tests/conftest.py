"""Browser setup for the TaskBoard functional tests, with a screenshot of every failed test."""
import os
 
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
 
BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000").rstrip("/")
SCREENSHOT_DIR = os.environ.get("SCREENSHOT_DIR", "reports/screenshots")
CHROME_BIN = os.environ.get("CHROME_BIN", "/usr/bin/chromium")
CHROMEDRIVER = os.environ.get("CHROMEDRIVER", "/usr/bin/chromedriver")
 
 
@pytest.fixture
def base_url():
    return BASE_URL
 
 
@pytest.fixture
def driver(request):
    options = Options()
    options.binary_location = CHROME_BIN
    for argument in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900"):
        options.add_argument(argument)
    service_args = os.environ.get("CHROMEDRIVER_ARGS", "").split()
    drv = webdriver.Chrome(service=Service(CHROMEDRIVER, service_args=service_args), options=options)
    yield drv
    drv.quit()
 
 
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a screenshot when a test fails, for debugging."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        drv = item.funcargs.get("driver")
        if drv is not None:
            os.makedirs(SCREENSHOT_DIR, exist_ok=True)
            drv.save_screenshot(os.path.join(SCREENSHOT_DIR, f"{item.name}.png"))
