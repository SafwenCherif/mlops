# Churn API: Lab 6, CI/CD with GitHub Actions and Jenkins

> MLOps module, Polytechnic School of Sousse. This report covers **Lab 6**: automatic tests, a GitHub Actions workflow, a Jenkins server in Docker, a declarative `Jenkinsfile`, and an automatic build triggered by a GitHub webhook through ngrok.
>
> Branches: `lab-6` (the lab work), merged into `develop` (the latest validated version of the project).

---

## Contents

1. [Summary](#1-summary)
2. [Architecture](#2-architecture)
3. [Branches and commits](#3-branches-and-commits)
4. [Files added in this lab](#4-files-added-in-this-lab)
5. [Part A: GitHub Actions](#5-part-a-github-actions)
6. [Part B: Jenkins](#6-part-b-jenkins)
7. [Problems encountered and how they were solved](#7-problems-encountered-and-how-they-were-solved)
8. [Security notes](#8-security-notes)
9. [How to reproduce](#9-how-to-reproduce)
10. [Lab 6 checklist](#10-lab-6-checklist)
11. [Differences from the lab PDF](#11-differences-from-the-lab-pdf)
12. [Screenshot index](#12-screenshot-index)

---

## 1. Summary

| Goal of the lab | Result | Proof |
|---|---|---|
| Make the API testable without a server | `train_ci.py` trains the model in the pipeline, `test_ci.py` runs 4 tests with `TestClient` | [pytest output](#51-train-and-test-locally), [shot 04](docs/lab6/screenshots/04-actions-first-run-green.png) |
| Automatic tests at each push (GitHub Actions) | `tests` job green on `lab-6` and `develop` | [shot 04](docs/lab6/screenshots/04-actions-first-run-green.png), [shot 06](docs/lab6/screenshots/06-actions-green-red-green.png) |
| See a pipeline fail (red) then succeed (green) | Commit `7bacae2` failed, commit `cfd1f63` went green | [shot 05](docs/lab6/screenshots/05-actions-deliberate-error-red.png), [shot 06](docs/lab6/screenshots/06-actions-green-red-green.png) |
| Build the Docker image in the pipeline | `image` job builds `churn-api`, runs only after `tests` passes | [shot 04](docs/lab6/screenshots/04-actions-first-run-green.png) |
| Publish to GHCR from `develop` only | `latest` and commit SHA tags pushed | [shot 08](docs/lab6/screenshots/08-develop-run-fixed-green.png), [shot 22](docs/lab6/screenshots/22-ghcr-jenkins-2-tag.png) |
| Run Jenkins in Docker with its plugins | `jenkins` container built from `jenkins/Dockerfile`, plugins from `plugins.txt` | [shot 10](docs/lab6/screenshots/10-jenkins-welcome-dashboard.png) |
| Declarative `Jenkinsfile` with a multibranch job | `churn-api` job builds `develop` and `lab-6` | [shot 11](docs/lab6/screenshots/11-jenkins-scan-repository-log.png), [shot 12](docs/lab6/screenshots/12-blue-ocean-develop-build.png) |
| Publish through Jenkins only on `develop` | `jenkins-1` and `jenkins-2` tags pushed to GHCR | [shot 14](docs/lab6/screenshots/14-ghcr-jenkins-1-tag.png), [shot 22](docs/lab6/screenshots/22-ghcr-jenkins-2-tag.png) |
| Expose Jenkins to GitHub with ngrok | Tunnel online with a static domain, Jenkins reachable through it | [shot 15](docs/lab6/screenshots/15-ngrok-onboarding.png), [shot 16](docs/lab6/screenshots/16-ngrok-install-authtoken.png), [shot 18](docs/lab6/screenshots/18-jenkins-through-ngrok.png) |
| Trigger the build with a webhook | Ping delivered with a green check, then an empty commit started a build without any click | [shot 19](docs/lab6/screenshots/19-github-webhook-ping.png), [shot 20](docs/lab6/screenshots/20-blue-ocean-branches-webhook-test.png) |

---

## 2. Architecture

```
                   git push (lab-6 or develop)
  Developer  ───────────────────────────────────►  GitHub: SafwenCherif/mlops
                                                      │                    │
                                  push triggers       │                    │  push event (webhook)
                                  the workflow        ▼                    ▼
                                         GitHub Actions (ci.yml)     POST /github-webhook/
                                         ├─ tests:  train + pytest        │
                                         └─ image:  docker build          ▼
                                              └─ develop only:      ngrok public address
                                                 push to GHCR        (static domain)
                                                                          │ tunnel
                                                                          ▼
                                                          Jenkins container (port 8080)
                                                          ├─ Docker CLI, Python, Git
                                                          └─ /var/run/docker.sock ──► Docker engine
                                                                          │
                                                                          ▼  Jenkinsfile
                                    Install ─► Train ─► Tests ─► Docker image ─► Publish to GHCR
                                                                                (develop only)
                                                                          │
                                                                          ▼
                             ghcr.io/safwencherif/churn-api:latest, :<commit SHA>, :jenkins-<n>
```

Two independent pipelines run on the same repository:

- **GitHub Actions** runs on the GitHub cloud. It needs no setup, and it starts on every push.
- **Jenkins** runs on your machine. It needs ngrok, because GitHub cannot reach `localhost`.

Both build the same image from the same `Dockerfile`, and both publish to the same registry on `develop`.

---

## 3. Branches and commits

| Branch | Role |
|---|---|
| `develop` | Latest validated version of the project. Only merged into, never worked on directly. |
| `lab-6` | Work branch for this lab. Merged into `develop` once everything passed. |
| `lab-5` | Lab 5 (Docker and Docker Compose). Merged into `develop` earlier. |
| `main`, `mlflow-lab3`, `mlflow-lab4` | Earlier work, kept as history. |

Commits made on `lab-6`, in order:

| Commit | Message | What it shows |
|---|---|---|
| `3381c3b` | `TP6: automatic tests and GitHub Actions workflow` | Part A files |
| `ec6e4b9` | `TP6: Jenkins server and Jenkinsfile` | Part B files. The first CI run is green. |
| `7bacae2` | `TP6: deliberate error to see CI fail` | The lab's deliberate break. CI turns red. |
| `cfd1f63` | `TP6: fix the health route` | The fix. CI turns green again. |
| `d049d1b` | `TP6: webhook test` | Empty commit used to test the webhook. |

Commit messages follow the lab convention `TPn: a short sentence`. All commits are authored by the repository owner.

---

## 4. Files added in this lab

| File | Purpose |
|---|---|
| `train_ci.py` | Trains the model on `churn_data.csv` with `random_state=42` and writes it to `model/`. It deletes the old folder first, so the script can be rerun. |
| `requirements-dev.txt` | Test tools only: `pytest==9.2.0` and `httpx==0.28.1`. They stay out of the Docker image. |
| `test_ci.py` | Four tests run against the API with `TestClient`. No server or port is needed. |
| `.github/workflows/ci.yml` | GitHub Actions workflow with two jobs: `tests` and `image`. |
| `jenkins/Dockerfile` | Jenkins LTS image (JDK 21) with Python 3, venv, the Docker CLI, and the plugins. |
| `jenkins/plugins.txt` | Plugins installed into the Jenkins image: git, github, github-branch-source, workflow-aggregator, pipeline-stage-view, blueocean, docker-workflow, credentials-binding, junit, timestamper. |
| `jenkins/docker-compose.yml` | Runs the Jenkins service on port 8080, with a `jenkins-data` volume and the host Docker socket mounted. |
| `Jenkinsfile` | Declarative pipeline with five stages: Install, Train, Tests, Docker image, Publish to GHCR. |

`app.py` is not changed by this lab. The only edit is the deliberate break and its revert, which leave the file as it was.

---

## 5. Part A: GitHub Actions

### 5.1 Train and test locally

```bash
python train_ci.py
pytest test_ci.py -v
```

Expected output: the model folder is created and the 4 tests pass.

```
test_ci.py::test_health PASSED                    [ 25%]
test_ci.py::test_at_risk_customer_leaves PASSED   [ 50%]
test_ci.py::test_loyal_customer_stays PASSED      [ 75%]
test_ci.py::test_invalid_data_rejected PASSED     [100%]
======== 4 passed, 1 warning in 2.30s ========
```

The one warning comes from the `httpx` dependency. It does not affect the result.

### 5.2 First workflow run

The first push of `lab-6` started the `CI churn` workflow. Both jobs passed in a total of 2 minutes 42 seconds, with `image` running after `tests`.

![First CI run is green](docs/lab6/screenshots/04-actions-first-run-green.png)

### 5.3 Deliberate failure (red)

A health route returning `"ko"` made `test_health` fail. The `image` job was skipped because `needs: tests` stopped it.

```
>       assert response.json() == {"status": "ko"}
E       AssertionError: assert {'status': 'ko'} == {'status': 'ok'}
1 failed, 3 passed
```

![Deliberate error: the tests job fails, the image job is skipped](docs/lab6/screenshots/05-actions-deliberate-error-red.png)

### 5.4 Fix (green again)

The route was restored to `"ok"`. The Actions history now shows three runs: green, red, green.

![Green, red, green history for lab-6](docs/lab6/screenshots/06-actions-green-red-green.png)

### 5.5 Merge into `develop` and publish

Merging `lab-6` into `develop` started a run on `develop`. The first attempt failed with `403 Forbidden` while the image was pushed to GHCR. The cause is explained in [section 7](#7-problems-encountered-and-how-they-were-solved). After the package access was fixed, the re-run passed.

![Failed develop run: the image push returned 403](docs/lab6/screenshots/07-develop-run-denied-403.png)

![Develop run after the fix: green, with the image published](docs/lab6/screenshots/08-develop-run-fixed-green.png)

---

## 6. Part B: Jenkins

### 6.1 Build and start Jenkins

```bash
cd jenkins
docker compose up -d --build
docker compose logs -f jenkins
```

The first build installs Jenkins, the Docker CLI, Python, and the plugins. The image is cached afterwards. Jenkins reports `Jenkins is fully up and running` when it is ready.

The first-start password is stored inside the container. It is read once with:

```bash
docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

### 6.2 First setup in the browser

Open http://localhost:8080, paste the password, then:

1. Choose **Select plugins to install**, then **None**, then **Install**. The plugins are already in the image.
2. Create an admin user with a strong password.
3. Keep the default URL and finish the setup.

![Jenkins welcome dashboard after setup](docs/lab6/screenshots/10-jenkins-welcome-dashboard.png)

### 6.3 Check that Jenkins can drive Docker

```bash
docker compose exec jenkins docker ps
```

The command lists the `jenkins` container itself, which proves that the Jenkins container reaches the Docker engine on the host through the mounted socket.

### 6.4 Credential `github-pat`

In **Manage Jenkins → Credentials → (global) → Add Credentials**:

| Field | Value |
|---|---|
| Kind | Username with password |
| Username | GitHub username (`SafwenCherif`) |
| Password | A GitHub classic token with `repo` and `write:packages` (stored encrypted, never in the repository) |
| ID | `github-pat` (the `Jenkinsfile` refers to this ID) |

### 6.5 Multibranch job `churn-api`

| Setting | Value |
|---|---|
| Branch source | GitHub, credential `github-pat` |
| Repository URL | `https://github.com/SafwenCherif/mlops` |
| Behaviour | Filter by name, include `develop lab-*` |
| Build configuration | by Jenkinsfile, script path `Jenkinsfile` |
| Scan trigger | Periodically, 1 day (fallback, the webhook does the real work) |

The scan log confirms that Jenkins found the `Jenkinsfile` on `develop` and on `lab-6`, and that it scheduled a build for each. `lab-5` was skipped because it has no `Jenkinsfile`, and `mlflow-lab3` and `mlflow-lab4` were excluded by the filter.

![Scan Repository Log: develop and lab-6 scheduled](docs/lab6/screenshots/11-jenkins-scan-repository-log.png)

### 6.6 The five stages

```groovy
pipeline {
    agent any
    options { timestamps(); disableConcurrentBuilds() }
    stages {
        stage('Install')      { /* python3 -m venv venv; pip install requirements + dev */ }
        stage('Train')        { /* venv/bin/python train_ci.py */ }
        stage('Tests')        { /* pytest --junitxml=report.xml, always publish junit */ }
        stage('Docker image') { /* docker build -t churn-api:$BUILD_NUMBER . */ }
        stage('Publish to GHCR') {
            when { branch 'develop' }
            /* withCredentials(github-pat) -> docker login, tag, push jenkins-<n> */
        }
    }
}
```

Blue Ocean draws the pipeline as boxes. On `develop`, all five stages ran, and the log ends with `Pipeline completed successfully`.

![Blue Ocean: the develop build with all stages green](docs/lab6/screenshots/12-blue-ocean-develop-build.png)

On `lab-6`, the publish stage is skipped. The first `lab-6` build showed this stage as queued for a while, then finished and skipped it.

![Blue Ocean: lab-6 build, publish stage queued](docs/lab6/screenshots/13-blue-ocean-lab6-publish-queued.png)

The Console Output of the `lab-6` build confirms the skip:

```
[Pipeline] stage (Publish to GHCR)
Stage "Publish to GHCR" skipped due to when conditional
[Pipeline] echo
Pipeline completed successfully
Finished: SUCCESS
```

### 6.7 Publishing through Jenkins

The `develop` build pushed the image to GHCR with the tag `jenkins-1`. The package page lists the tags `latest`, `jenkins-1`, the earlier `cfd1f63` tag from GitHub Actions, and `1.0` from Lab 5.

![GHCR: jenkins-1 tag pushed by Jenkins](docs/lab6/screenshots/14-ghcr-jenkins-1-tag.png)

### 6.8 Exposing Jenkins with ngrok

Jenkins runs on `localhost:8080`, which GitHub cannot reach. ngrok creates a public HTTPS address that forwards to port 8080.

1. Create a free ngrok account, then choose **Share Localhost**.
2. Install the ngrok CLI and register the authtoken once.
3. Start the tunnel with a static domain, so the webhook address does not change on restart:

```bash
ngrok http 8080 --url https://<your-static-domain>.ngrok-free.dev
```

![ngrok onboarding: choose Share Localhost](docs/lab6/screenshots/15-ngrok-onboarding.png)

![ngrok setup page: install and authtoken commands](docs/lab6/screenshots/16-ngrok-install-authtoken.png)

The Jenkins dashboard opens through the public address and lists the `churn-api` job:

![Jenkins reached through the ngrok tunnel](docs/lab6/screenshots/18-jenkins-through-ngrok.png)

### 6.9 GitHub webhook

On GitHub, **Settings → Webhooks → Add webhook**:

| Field | Value |
|---|---|
| Payload URL | `https://<your-static-domain>.ngrok-free.dev/github-webhook/` (final slash required) |
| Content type | `application/json` |
| Secret | empty for the lab |
| SSL verification | enabled |
| Events | just the push event |

GitHub sends a ping on creation. The delivery shows a green check, which means Jenkins accepted it.

![Webhook ping delivered (green check)](docs/lab6/screenshots/19-github-webhook-ping.png)

### 6.10 Automatic build from a push

An empty commit on `lab-6` (`d049d1b`, `TP6: webhook test`) started a `lab-6` build with no click in Jenkins. After merging `lab-6` into `develop`, the `develop` build started the same way.

```bash
git commit --allow-empty -m "TP6: webhook test"
git push
```

![Blue Ocean branches: lab-6 rebuilt after the webhook test](docs/lab6/screenshots/20-blue-ocean-branches-webhook-test.png)

![Blue Ocean branches: develop finished after the merge](docs/lab6/screenshots/21-blue-ocean-branches-develop-done.png)

The `develop` build pushed `jenkins-2` to GHCR:

![GHCR: jenkins-2 tag pushed by the webhook-triggered build](docs/lab6/screenshots/22-ghcr-jenkins-2-tag.png)

---

## 7. Problems encountered and how they were solved

| Symptom | Cause | Solution |
|---|---|---|
| `denied` / `403 Forbidden` on the GitHub Actions push (shot 07) | The `churn-api` package was created earlier with a personal token. The workflow's built-in `GITHUB_TOKEN` had no access to it. | On the package page, **Package settings → Manage Actions access**, added the repository with the **Write** role. Re-ran the job. |
| `Cannot connect to the Docker daemon` | Docker stopped after the computer went to sleep. | `sudo systemctl start docker` |
| `docker compose up --build` fails with `mkdir ~/.docker/buildx: permission denied` | `~/.docker` was created by root earlier. | `sudo chown -R safwen-cherif:safwen-cherif ~/.docker` |
| Lab 5 app did not log `Model loaded from` in `docker logs` | Python buffers stdout in a pipe. | `print(..., flush=True)` in `app.py` |
| A `lab-6` build stayed queued at the publish stage (shot 13) | Most likely the stage waited for a free executor while the `develop` build was running (not confirmed). | Waited. The build then finished and skipped the stage. |
| The lab's test data used English field names | This project's API uses French fields (`salaire`, `abonnement`, `anciennete`, `consommation`). | `train_ci.py`, `test_ci.py` and `register_model_docker.py` use the French names. |
| A new script could overwrite the Lab 4 `register_model.py` | The lab asks for the same file name. | The Lab 5 script is named `register_model_docker.py`, and the Lab 4 file was restored from git. |

---

## 8. Security notes

- **No secret is stored in the repository.** GitHub tokens, the Docker Hub token and the ngrok authtoken were entered only in the terminal (with `read -rs`), in Jenkins Credentials (encrypted), or in the ngrok configuration.
- **Tokens are removed from the shell.** The lab's `unset` and `docker logout` steps remove the token variables and the saved registry logins after each publish. Run them again if you publish from a new terminal.
- **Jenkins is exposed only while ngrok runs.** Anyone who knows the public address can reach the login page, so the admin password must be strong, and the tunnel is closed after each session.
- **The Jenkins container mounts the Docker socket.** That gives full control of the host's Docker engine. This is acceptable for a lab on a personal machine with a repository you own, and not for a shared machine.
- **Image visibility.** The GHCR package is private by default. The Docker Hub repository is public by default, and it contains the trained model, so it should be set to private.
- **Token hygiene.** The lab's GitHub token (`jenkins-ghcr-tp6`) and the Docker Hub token should be revoked at the end of the module, and the webhook should be deleted once ngrok stops.

---

## 9. How to reproduce

```bash
# 1. Train and test locally
python train_ci.py
pip install -r requirements.txt -r requirements-dev.txt
pytest test_ci.py -v

# 2. CI: push a lab branch, GitHub Actions runs the workflow
git push origin lab-6

# 3. Jenkins: start the server from its folder
cd jenkins && docker compose up -d --build

# 4. Expose it, then point the webhook to it
ngrok http 8080 --url https://<your-static-domain>.ngrok-free.dev

# 5. Merge into develop to publish from both pipelines
git switch develop && git merge lab-6 && git push origin develop
```

---

## 10. Lab 6 checklist

- [x] `lab-6` branch created, and the star is on it
- [x] `pytest test_ci.py -v` shows 4 passed
- [x] The `CI churn` workflow is green on `lab-6`
- [x] A red run (broken test) was seen, then a green run (fixed)
- [x] `churn-api` appears in Packages with `latest`, the commit SHA, `jenkins-1` and `jenkins-2`
- [x] Jenkins responds on port 8080 and the pipeline plugins are in use
- [x] The `churn-api` build is green in Blue Ocean, with 5 stages
- [x] The webhook delivery is accepted, and a `git push` starts a build by itself
- [x] The `Publish to GHCR` stage is green on `develop` and skipped on `lab-6`
- [x] `lab-6` is merged into `develop`, and `develop` is pushed to GitHub
- [ ] Optional: `docker pull ghcr.io/safwencherif/churn-api:latest`, then run `test_api.py` against it
- [ ] `ngrok` stopped, Jenkins container stopped with `docker compose down`
- [ ] Webhook deleted on GitHub, and the lab token revoked

---

## 11. Differences from the lab PDF

| Lab PDF | This repository | Reason |
|---|---|---|
| Branch `tp6-ci-cd` | `lab-6` | Same naming as the earlier labs in this repository (`lab-5`, `mlflow-lab4`). |
| Trigger on `tp*` branches | Trigger on `develop` and `lab-*` | Matches the `lab-N` naming. |
| English fields (`subscription`, `salary`, ...) | French fields (`abonnement`, `salaire`, ...) | The API from Lab 4 uses French fields. |
| Windows PowerShell commands | Linux bash commands | The machine runs Linux. |
| Static ngrok address changes on restart | A free static domain | Avoids changing the webhook each session. |

---

## 12. Screenshot index

| # | File | What it shows |
|---|---|---|
| 04 | [04-actions-first-run-green.png](docs/lab6/screenshots/04-actions-first-run-green.png) | First CI run on `lab-6`, green |
| 05 | [05-actions-deliberate-error-red.png](docs/lab6/screenshots/05-actions-deliberate-error-red.png) | Deliberate error: `tests` red, `image` skipped |
| 06 | [06-actions-green-red-green.png](docs/lab6/screenshots/06-actions-green-red-green.png) | Run history: green, red, green |
| 07 | [07-develop-run-denied-403.png](docs/lab6/screenshots/07-develop-run-denied-403.png) | `develop` publish failed with 403 |
| 08 | [08-develop-run-fixed-green.png](docs/lab6/screenshots/08-develop-run-fixed-green.png) | `develop` publish green after the package fix |
| 10 | [10-jenkins-welcome-dashboard.png](docs/lab6/screenshots/10-jenkins-welcome-dashboard.png) | Jenkins dashboard after setup |
| 11 | [11-jenkins-scan-repository-log.png](docs/lab6/screenshots/11-jenkins-scan-repository-log.png) | Multibranch scan: `develop` and `lab-6` scheduled |
| 12 | [12-blue-ocean-develop-build.png](docs/lab6/screenshots/12-blue-ocean-develop-build.png) | Blue Ocean: `develop` build, all stages green |
| 13 | [13-blue-ocean-lab6-publish-queued.png](docs/lab6/screenshots/13-blue-ocean-lab6-publish-queued.png) | Blue Ocean: `lab-6` build, publish stage waiting |
| 14 | [14-ghcr-jenkins-1-tag.png](docs/lab6/screenshots/14-ghcr-jenkins-1-tag.png) | GHCR: `jenkins-1` tag |
| 15 | [15-ngrok-onboarding.png](docs/lab6/screenshots/15-ngrok-onboarding.png) | ngrok onboarding |
| 16 | [16-ngrok-install-authtoken.png](docs/lab6/screenshots/16-ngrok-install-authtoken.png) | ngrok install and authtoken |
| 18 | [18-jenkins-through-ngrok.png](docs/lab6/screenshots/18-jenkins-through-ngrok.png) | Jenkins through the public tunnel |
| 19 | [19-github-webhook-ping.png](docs/lab6/screenshots/19-github-webhook-ping.png) | Webhook ping delivered |
| 20 | [20-blue-ocean-branches-webhook-test.png](docs/lab6/screenshots/20-blue-ocean-branches-webhook-test.png) | `lab-6` rebuilt after the webhook test |
| 21 | [21-blue-ocean-branches-develop-done.png](docs/lab6/screenshots/21-blue-ocean-branches-develop-done.png) | `develop` build finished |
| 22 | [22-ghcr-jenkins-2-tag.png](docs/lab6/screenshots/22-ghcr-jenkins-2-tag.png) | GHCR: `jenkins-2` tag |

Screenshots of the Jenkins admin form and of the ngrok terminal are not included, because they show a personal email address. The Lab 5 screenshots are not part of this folder.
