# Official Jenkins image (LTS version, Java 21)
FROM jenkins/jenkins:lts-jdk21

# System installations require administrator rights
USER root

# 1. Python (to train and test) and curl (to download Docker's key)
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl python3 python3-venv python3-pip \
 && rm -rf /var/lib/apt/lists/*

# 2. The Docker client (without the engine), from Docker's official repository
RUN install -m 0755 -d /etc/apt/keyrings \
 && curl -fsSL https://download.docker.com/linux/debian/gpg \
      -o /etc/apt/keyrings/docker.asc \
 && . /etc/os-release \
 && ARCH=$(dpkg --print-architecture) \
 && echo "deb [arch=$ARCH signed-by=/etc/apt/keyrings/docker.asc] \
      https://download.docker.com/linux/debian $VERSION_CODENAME stable" \
      > /etc/apt/sources.list.d/docker.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends docker-ce-cli \
 && rm -rf /var/lib/apt/lists/*

# 3. The plugins listed in plugins.txt (one plugin per line)
COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt

USER jenkins
