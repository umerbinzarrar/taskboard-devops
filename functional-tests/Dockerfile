# Selenium functional tests for TaskBoard: Python, pytest, Selenium, Chromium and ChromeDriver.
FROM python:3.12-slim
 
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
 
WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY conftest.py test_taskboard.py ./
 
ENV CHROME_BIN=/usr/bin/chromium \
    CHROMEDRIVER=/usr/bin/chromedriver \
    BASE_URL=http://web:5000 \
    SCREENSHOT_DIR=/reports/screenshots \
    HOME=/tmp
 
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/reports/functional-report.xml", "--html=/reports/functional-report.html", "--self-contained-html"]
