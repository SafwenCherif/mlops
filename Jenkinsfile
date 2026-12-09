// Jenkinsfile: the pipeline is described in a versioned file
pipeline {
    // agent any: run on any available agent
    agent any

    options {
        timestamps()                    // timestamp each log line
        disableConcurrentBuilds()       // never two simultaneous builds per branch
    }

    stages {
        stage('Install') {
            steps {
                // we call the venv programs directly (no need to activate it)
                sh 'python3 -m venv venv'
                sh 'venv/bin/pip install -r requirements.txt -r requirements-dev.txt'
            }
        }
        stage('Train') {
            steps {
                sh 'venv/bin/python train_ci.py'
            }
        }
        stage('Tests') {
            steps {
                // --junitxml: write a report readable by Jenkins
                sh 'venv/bin/pytest test_ci.py -v --junitxml=report.xml'
            }
            post {
                // always: publish the report even if a test failed
                always {
                    junit 'report.xml'
                }
            }
        }
        stage('Docker image') {
            steps {
                // BUILD_NUMBER: build number, provided by Jenkins
                sh 'docker build -t churn-api:$BUILD_NUMBER .'
            }
        }
        stage('Publish to GHCR') {
            // when: this stage runs only on the develop branch
            when { branch 'develop' }
            steps {
                // withCredentials: injects "github-pat" without displaying it
                withCredentials([usernamePassword(credentialsId: 'github-pat',
                                                  usernameVariable: 'GH_USER',
                                                  passwordVariable: 'GH_TOKEN')]) {
                    sh '''
                        echo "$GH_TOKEN" | docker login ghcr.io -u "$GH_USER" --password-stdin
                        IMAGE=ghcr.io/$(echo "$GH_USER" | tr A-Z a-z)/churn-api:jenkins-$BUILD_NUMBER
                        docker tag churn-api:$BUILD_NUMBER $IMAGE
                        docker push $IMAGE
                    '''
                }
            }
            post {
                always {
                    sh 'docker logout ghcr.io'
                }
            }
        }
    }

    post {
        success { echo "Pipeline completed successfully" }
        failure { echo "Pipeline failed: open the log of the red stage" }
    }
}
