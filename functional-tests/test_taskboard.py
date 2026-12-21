"""Selenium functional tests for the TaskBoard microservices application.
 
Each test drives the web front end in a real browser. The page is filled by the
task service (tasks in PostgreSQL) and the stats service (summary), so these tests
exercise all three services and the database together.
"""
import uuid
 
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
 
WAIT_SECONDS = 10
 
 
def wait_for(driver, locator):
    return WebDriverWait(driver, WAIT_SECONDS).until(EC.visibility_of_element_located(locator))
 
 
def wait_until(driver, condition):
    """Wait for a condition, ignoring elements replaced while the page reloads."""
    wait = WebDriverWait(driver, WAIT_SECONDS, ignored_exceptions=(StaleElementReferenceException,))
    return wait.until(condition)
 
 
def stat(driver, name):
    return int(wait_for(driver, (By.ID, f"stat-{name}")).text)
 
 
def unique_title(prefix):
    return f"{prefix} {uuid.uuid4().hex[:8]}"
 
 
def add_task(driver, title):
    field = wait_for(driver, (By.ID, "title"))
    field.clear()
    field.send_keys(title)
    driver.find_element(By.ID, "add-button").click()
    return wait_for(driver, (By.XPATH, f"//li[span[@class='task-title' and text()='{title}']]"))
 
 
def find_task(driver, title):
    return driver.find_elements(By.XPATH, f"//li[span[@class='task-title' and text()='{title}']]")
 
 
# Test 1: the page loads with data from all services.
def test_home_page_loads(driver, base_url):
    driver.get(base_url + "/")
    assert driver.title == "TaskBoard"
    assert wait_for(driver, (By.ID, "page-heading")).text == "TaskBoard"
    assert wait_for(driver, (By.CSS_SELECTOR, '[data-testid="stats"]')).is_displayed()
    assert driver.find_element(By.ID, "version").text != ""
    assert driver.find_elements(By.ID, "error-message") == []
 
 
# Test 2: adding a task saves it and updates the stats.
def test_add_task_appears_in_list_and_stats(driver, base_url):
    driver.get(base_url + "/")
    total_before = stat(driver, "total")
    title = unique_title("Write report")
    add_task(driver, title)
    assert len(find_task(driver, title)) == 1
    assert stat(driver, "total") == total_before + 1
 
 
# Test 3: completing a task is saved and counted as done.
def test_complete_task_updates_stats(driver, base_url):
    driver.get(base_url + "/")
    title = unique_title("Deploy app")
    item = add_task(driver, title)
    done_before = stat(driver, "done")
    item.find_element(By.CLASS_NAME, "toggle-button").click()
    wait_until(driver, lambda d: "done" in find_task(d, title)[0].get_attribute("class"))
    assert stat(driver, "done") == done_before + 1
 
 
# Test 4: deleting a task removes it.
def test_delete_task_removes_it(driver, base_url):
    driver.get(base_url + "/")
    title = unique_title("Temporary")
    item = add_task(driver, title)
    total_before = stat(driver, "total")
    item.find_element(By.CLASS_NAME, "delete-button").click()
    wait_until(driver, lambda d: find_task(d, title) == [])
    assert stat(driver, "total") == total_before - 1
 
 
# Test 5: a blank title is refused with a message.
def test_blank_title_shows_error(driver, base_url):
    driver.get(base_url + "/")
    total_before = stat(driver, "total")
    field = wait_for(driver, (By.ID, "title"))
    field.send_keys("   ")
    driver.find_element(By.ID, "add-button").click()
    assert wait_for(driver, (By.ID, "error-message")).text == "Please enter a task title."
    assert stat(driver, "total") == total_before
 
 
# Test 6: the stats service agrees with the task list.
def test_stats_match_task_list(driver, base_url):
    driver.get(base_url + "/")
    add_task(driver, unique_title("Check stats"))
    tasks = driver.find_elements(By.CSS_SELECTOR, "#task-list li.task")
    done = driver.find_elements(By.CSS_SELECTOR, "#task-list li.task.done")
    assert stat(driver, "total") == len(tasks)
    assert stat(driver, "done") == len(done)
    assert stat(driver, "pending") == len(tasks) - len(done)
