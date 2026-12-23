# Blood for Linux and what its tests need, for `run.py --linux`.
FROM ubuntu:24.04
ARG TARGETARCH
ARG BLOOD=0.0.20
RUN apt-get update -qq \
 && apt-get install -yqq --no-install-recommends clang lld libc6-dev ca-certificates curl >/dev/null \
 && rm -rf /var/lib/apt/lists/*
RUN set -e; arch=$(echo "$TARGETARCH" | sed s/amd64/x86_64/); file="blood-$BLOOD-linux-$arch.tar.gz"; \
    cd /tmp; for f in "$file" SHA256SUMS.txt; do \
      curl -fsSLO "https://github.com/anomalyco/blood/releases/download/v$BLOOD/$f"; done; \
    grep " $file\$" SHA256SUMS.txt | sha256sum -c; mkdir /opt/blood; tar xzf "$file" -C /opt/blood; rm "$file"
ENV PATH=/opt/blood:$PATH
