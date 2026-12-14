// BookShelf CI/CD pipeline - DevOps Assignment 3
// Trigger : GitHub webhook (push to this repository)
// Flow    : checkout app -> build & deploy with Docker Compose -> fetch Selenium tests from GitHub
//           -> run tests in a headless-Chrome Docker container -> email results to the person who pushed
pipeline {
    agent any

    triggers {
        githubPush()
    }

    options {
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        timeout(time: 30, unit: 'MINUTES')
    }

    environment {
        TESTS_REPO   = 'https://github.com/Faiqster/bookshelf-selenium-tests.git'
        COMPOSE_NET  = 'bookshelf_default'          // network created by docker compose (project "bookshelf")
        TEST_IMAGE   = 'bookshelf-selenium-tests:latest'
        SENDER_EMAIL = 'muhammadfaiqkhanofficial@gmail.com'
    }

    stages {
        stage('Checkout Application') {
            steps {
                checkout scm
                script {
                    // Read the pusher's details from the commit itself - nothing is hard-coded.
                    env.COMMITTER_EMAIL = sh(script: "git log -1 --pretty=format:'%ae'", returnStdout: true).trim()
                    env.COMMITTER_NAME  = sh(script: "git log -1 --pretty=format:'%an'", returnStdout: true).trim()
                    env.COMMIT_SHA      = sh(script: "git rev-parse --short HEAD", returnStdout: true).trim()
                    env.COMMIT_MSG      = sh(script: "git log -1 --pretty=format:'%s'", returnStdout: true).trim()
                    echo "Commit ${env.COMMIT_SHA} by ${env.COMMITTER_NAME} <${env.COMMITTER_EMAIL}>: ${env.COMMIT_MSG}"
                }
            }
        }

        stage('Build & Deploy') {
            steps {
                sh 'docker compose up -d --build'
                // wait until the app answers its health check (it waits for MySQL first)
                sh '''
                    for i in $(seq 1 60); do
                      if docker exec bookshelf-web python -c "import urllib.request;urllib.request.urlopen('http://localhost:5000/health')" 2>/dev/null; then
                        echo "Application is up"; exit 0
                      fi
                      sleep 3
                    done
                    echo "Application did not become healthy"; docker compose logs --tail=50; exit 1
                '''
                sh 'docker compose ps'
            }
        }

        stage('Fetch Tests') {
            steps {
                dir('selenium-tests') {
                    git branch: 'main', url: "${env.TESTS_REPO}"
                }
            }
        }

        stage('Test (Selenium, headless Chrome in Docker)') {
            steps {
                dir('selenium-tests') {
                    sh 'docker build -t $TEST_IMAGE .'
                    sh 'rm -rf reports && mkdir -p reports'
                    script {
                        def status = sh(returnStatus: true, script: '''
                            docker run --rm \
                              --network $COMPOSE_NET \
                              --shm-size=1g \
                              -u $(id -u):$(id -g) -e HOME=/tmp \
                              -e APP_URL=http://web:5000 \
                              -v "$PWD/reports:/tests/reports" \
                              $TEST_IMAGE
                        ''')
                        echo "pytest exit code: ${status}"
                    }
                }
            }
            post {
                always {
                    // marks the build UNSTABLE if any test failed
                    junit testResults: 'selenium-tests/reports/results.xml', allowEmptyResults: true
                    archiveArtifacts artifacts: 'selenium-tests/reports/*', allowEmptyArchive: true
                }
            }
        }
    }

    post {
        always {
            emailext(
                to: "${env.COMMITTER_EMAIL}",
                from: "BookShelf Jenkins <${env.SENDER_EMAIL}>",
                replyTo: "${env.SENDER_EMAIL}",
                subject: "[Jenkins] ${currentBuild.currentResult}: ${env.JOB_NAME} #${env.BUILD_NUMBER} - Selenium test results",
                mimeType: 'text/html',
                attachmentsPattern: 'selenium-tests/reports/report.html,selenium-tests/reports/results.xml',
                body: """
                    <h2>BookShelf pipeline: ${currentBuild.currentResult}</h2>
                    <p>Hi ${env.COMMITTER_NAME},<br>your push triggered the Jenkins pipeline. Here are the Selenium test results.</p>
                    <table border="1" cellpadding="6" cellspacing="0">
                      <tr><td><b>Commit</b></td><td>${env.COMMIT_SHA} - ${env.COMMIT_MSG}</td></tr>
                      <tr><td><b>Pushed by</b></td><td>${env.COMMITTER_NAME} &lt;${env.COMMITTER_EMAIL}&gt;</td></tr>
                      <tr><td><b>Total tests</b></td><td>\${TEST_COUNTS,var="total"}</td></tr>
                      <tr><td><b>Passed</b></td><td>\${TEST_COUNTS,var="pass"}</td></tr>
                      <tr><td><b>Failed</b></td><td>\${TEST_COUNTS,var="fail"}</td></tr>
                      <tr><td><b>Skipped</b></td><td>\${TEST_COUNTS,var="skip"}</td></tr>
                      <tr><td><b>Build</b></td><td><a href="${env.BUILD_URL}">${env.BUILD_URL}</a></td></tr>
                    </table>
                    <h3>Test cases</h3>
                    <pre>\${FAILED_TESTS, showStack=false}</pre>
                    <p>The full HTML report (report.html) and JUnit XML are attached.</p>
                """
            )
        }
    }
}
