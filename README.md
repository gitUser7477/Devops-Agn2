# Agn2 - Student Manager

Node.js + Express + MySQL app (Students, Courses, Enrollments).

Environment variables: DB_HOST, DB_PORT (default 3306), DB_USER, DB_PASSWORD, DB_NAME, PORT (default 3000).

    npm install
    npm start

Health check: /health
SP23-BDS-033

## Selenium tests

17 headless Chrome tests are in `tests/`. Jenkins builds that folder into a container and runs it against the deployed app.
