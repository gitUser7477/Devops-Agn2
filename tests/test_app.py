import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://localhost:8082").rstrip("/")


@pytest.fixture(scope="session")
def driver():
    options = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--window-size=1366,900"):
        options.add_argument(arg)
    if os.getenv("CHROME_BIN"):
        options.binary_location = os.getenv("CHROME_BIN")
    path = os.getenv("CHROMEDRIVER")
    d = webdriver.Chrome(options=options, service=Service(path) if path else Service())
    yield d
    d.quit()


# ---------- helpers ----------
def uid():
    return uuid.uuid4().hex[:8]


def open_page(driver, path):
    driver.get(BASE_URL + path)


def submit(driver, button):
    """Click a button and wait for the next page to load."""
    old = driver.find_element(By.TAG_NAME, "html")
    button.click()
    wait = WebDriverWait(driver, 10)
    wait.until(EC.staleness_of(old))
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "h2")))


def fill(driver, name, value):
    box = driver.find_element(By.NAME, name)
    box.clear()
    box.send_keys(value)


def click_text(driver, text):
    submit(driver, driver.find_element(By.XPATH, f"//button[text()='{text}']"))


def rows_with(driver, text):
    return driver.find_elements(By.XPATH, f"//table//tr[td[contains(., '{text}')]]")


def message(driver):
    return driver.find_element(By.CLASS_NAME, "msg").text


def add_student(driver, name, email, roll):
    open_page(driver, "/students")
    fill(driver, "name", name)
    fill(driver, "email", email)
    fill(driver, "roll_no", roll)
    click_text(driver, "Add Student")


def add_course(driver, code, title, hours="3"):
    open_page(driver, "/courses")
    fill(driver, "code", code)
    fill(driver, "title", title)
    fill(driver, "credit_hours", hours)
    click_text(driver, "Add Course")


def delete_rows(driver, path, text, label="Delete"):
    open_page(driver, path)
    while rows_with(driver, text):
        row = rows_with(driver, text)[0]
        submit(driver, row.find_element(By.XPATH, f".//button[text()='{label}']"))


def count(driver, label):
    open_page(driver, "/")
    xpath = f"//div[@class='cards']/div[contains(., '{label}')]/h2"
    return int(driver.find_element(By.XPATH, xpath).text)


# ---------- test data (removed after each test) ----------
@pytest.fixture
def student(driver):
    tag = uid()
    data = {"name": f"Student {tag}", "email": f"s{tag}@test.com", "roll": f"R-{tag}"}
    add_student(driver, **data)
    yield data
    delete_rows(driver, "/students", data["roll"])


@pytest.fixture
def course(driver):
    tag = uid()
    data = {"code": f"C-{tag}", "title": f"Course {tag}"}
    add_course(driver, **data)
    yield data
    delete_rows(driver, "/courses", data["code"])


def enroll(driver, student, course):
    open_page(driver, "/enrollments")
    Select(driver.find_element(By.NAME, "student_id")).select_by_visible_text(
        f"{student['name']} ({student['roll']})")
    Select(driver.find_element(By.NAME, "course_id")).select_by_visible_text(
        f"{course['code']} - {course['title']}")
    click_text(driver, "Enroll")


# ---------- tests ----------
def test_01_dashboard_loads(driver):
    open_page(driver, "/")
    assert "Student Manager" in driver.title
    assert driver.find_element(By.TAG_NAME, "h2").text == "Dashboard"


def test_02_navigation_links(driver):
    open_page(driver, "/")
    for link in ("Students", "Courses", "Enrollments", "Dashboard"):
        submit(driver, driver.find_element(By.LINK_TEXT, link))
        assert driver.find_element(By.TAG_NAME, "h2").text == link


def test_03_health_check_reports_database(driver):
    driver.get(BASE_URL + "/health")
    assert '"database":"connected"' in driver.page_source


def test_04_add_student(driver, student):
    open_page(driver, "/students")
    row = rows_with(driver, student["roll"])[0].text
    assert student["name"] in row and student["email"] in row


def test_05_duplicate_student_rejected(driver, student):
    add_student(driver, "Copy", student["email"], student["roll"])
    assert "already exists" in message(driver)
    assert len(rows_with(driver, student["roll"])) == 1


def test_06_student_name_required(driver):
    open_page(driver, "/students")
    driver.find_element(By.XPATH, "//button[text()='Add Student']").click()
    box = driver.find_element(By.NAME, "name")
    assert box.get_property("validationMessage") != ""


def test_07_invalid_email_blocked(driver):
    tag = uid()
    open_page(driver, "/students")
    fill(driver, "name", "Bad Email")
    fill(driver, "email", "not-an-email")
    fill(driver, "roll_no", f"R-{tag}")
    driver.find_element(By.XPATH, "//button[text()='Add Student']").click()
    assert driver.find_element(By.NAME, "email").get_property("validationMessage") != ""
    open_page(driver, "/students")
    assert not rows_with(driver, f"R-{tag}")


def test_08_delete_student(driver, student):
    delete_rows(driver, "/students", student["roll"])
    assert not rows_with(driver, student["roll"])


def test_09_add_course(driver, course):
    open_page(driver, "/courses")
    assert course["title"] in rows_with(driver, course["code"])[0].text


def test_10_duplicate_course_rejected(driver, course):
    add_course(driver, course["code"], "Another title")
    assert "already exists" in message(driver)
    assert len(rows_with(driver, course["code"])) == 1


def test_11_credit_hours_limit(driver):
    open_page(driver, "/courses")
    fill(driver, "code", f"C-{uid()}")
    fill(driver, "title", "Too many hours")
    fill(driver, "credit_hours", "9")
    driver.find_element(By.XPATH, "//button[text()='Add Course']").click()
    box = driver.find_element(By.NAME, "credit_hours")
    assert box.get_property("validationMessage") != ""


def test_12_delete_course(driver, course):
    delete_rows(driver, "/courses", course["code"])
    assert not rows_with(driver, course["code"])


def test_13_enroll_student(driver, student, course):
    enroll(driver, student, course)
    assert course["code"] in rows_with(driver, student["roll"])[0].text


def test_14_duplicate_enrollment_rejected(driver, student, course):
    enroll(driver, student, course)
    enroll(driver, student, course)
    assert "already enrolled" in message(driver)
    assert len(rows_with(driver, student["roll"])) == 1


def test_15_save_grade(driver, student, course):
    enroll(driver, student, course)
    row = rows_with(driver, student["roll"])[0]
    row.find_element(By.NAME, "grade").send_keys("A")
    submit(driver, row.find_element(By.XPATH, ".//button[text()='Save']"))
    saved = rows_with(driver, student["roll"])[0].find_element(By.NAME, "grade")
    assert saved.get_attribute("value") == "A"


def test_16_remove_enrollment(driver, student, course):
    enroll(driver, student, course)
    delete_rows(driver, "/enrollments", student["roll"], label="Remove")
    assert not rows_with(driver, student["roll"])


def test_17_dashboard_count_updates(driver):
    before = count(driver, "Students")
    tag = uid()
    add_student(driver, "Counter", f"{tag}@test.com", f"R-{tag}")
    try:
        assert count(driver, "Students") == before + 1
    finally:
        delete_rows(driver, "/students", f"R-{tag}")
