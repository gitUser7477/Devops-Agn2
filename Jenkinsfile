pipeline {
  agent any
  triggers { githubPush() }
  stages {
    stage('Checkout') {
      steps {
        checkout scm
        script {
          // who pushed: taken from the commit in the APP repo
          env.PUSHER = sh(script: 'git log -1 --pretty=%ae', returnStdout: true).trim()
        }
        sh 'rm -f results.txt'
      }
    }
    stage('Deploy') {
      steps {
        // --force-recreate so new code is actually loaded
        sh 'docker compose -p part2 -f docker-compose.jenkins.yml up -d --force-recreate'
        sh '''
          for i in $(seq 1 60); do
            curl -fs http://localhost:8082/health && exit 0
            sleep 3
          done
          echo "App did not become healthy"
          exit 1
        '''
      }
    }
    stage('Test') {
      steps {
        sh 'docker build -t agn3-tests ./tests'
        sh '''
          docker run --rm --network host -e BASE_URL=http://localhost:8082 agn3-tests > results.txt 2>&1 || { cat results.txt; exit 1; }
          cat results.txt
        '''
      }
    }
  }
  post {
    always {
      script {
        if (!env.PUSHER || env.PUSHER.toLowerCase().endsWith('users.noreply.github.com')) {
          echo "No deliverable email in the commit (${env.PUSHER}), mail not sent."
        } else {
          def results = fileExists('results.txt') ? readFile('results.txt') : 'Tests did not run. See the console output.'
          mail(
            to: env.PUSHER,
            subject: "Student Manager tests: ${currentBuild.currentResult} (#${env.BUILD_NUMBER})",
            body: "Build result: ${currentBuild.currentResult}\nBuild: ${env.BUILD_URL}\n\n${results}"
          )
        }
      }
    }
  }
}
