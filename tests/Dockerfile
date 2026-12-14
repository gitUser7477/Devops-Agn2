FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*
ENV CHROMEDRIVER=/usr/bin/chromedriver \
    CHROME_BIN=/usr/bin/chromium
WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY test_app.py .
CMD ["pytest", "-v", "test_app.py"]
