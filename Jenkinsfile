pipeline {
    agent any

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timeout(time: 8, unit: 'MINUTES')
    }

    triggers {
        githubPush()
    }

    environment {
        KUBECONFIG = '/var/lib/jenkins/.kube/config'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    // Read from the pushed commit, never written here.
                    env.COMMITTER_EMAIL = sh(script: 'git log -1 --pretty=%ae', returnStdout: true).trim()
                }
            }
        }

        stage('Route alerts to committer') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'gmail-smtp',
                        usernameVariable: 'SMTP_USER', passwordVariable: 'SMTP_PASSWORD')]) {
                    sh 'sh monitoring/render-alertmanager.sh'
                    sh 'curl -fsS -X POST http://127.0.0.1:9093/-/reload'
                }
            }
        }

        stage('Build, push and roll out') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        IMAGE="$DH_USER/shelfmate-web:$BUILD_NUMBER"
                        docker build -t "$IMAGE" .
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker push "$IMAGE"
                        kubectl set image deployment/web web="$IMAGE"
                        kubectl rollout status deployment/web --timeout=180s
                    '''
                }
            }
        }
    }

    post {
        failure {
            emailext(to: env.COMMITTER_EMAIL,
                     subject: "ShelfMate deploy #${env.BUILD_NUMBER} failed",
                     body: "See ${env.BUILD_URL}console")
        }
        always {
            sh 'docker logout; docker image prune -af --filter until=1h'
        }
    }
}
