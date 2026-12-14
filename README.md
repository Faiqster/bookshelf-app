# BookShelf - Flask + MySQL library manager

Simple web app for DevOps Assignment 3 (CSC418). Users can add, view, edit, search and delete books; data is stored in MySQL.

## Run locally
```bash
docker compose up -d --build   # app on http://localhost
docker compose down            # stop
```

## CI/CD
`Jenkinsfile` runs on Jenkins (AWS EC2) on every push via a GitHub webhook:
1. checkout this repo and read the committer's email from the commit
2. build & deploy with Docker Compose (Flask + MySQL)
3. fetch the Selenium tests from [bookshelf-selenium-tests](https://github.com/Faiqster/bookshelf-selenium-tests)
4. run them in a headless-Chrome Docker container
5. email the results to the person who pushed
