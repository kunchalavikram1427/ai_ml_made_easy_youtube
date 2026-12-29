# Ubuntu 26.04 with systemd as PID 1, for practising services and timers.
FROM ubuntu:26.04
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      systemd systemd-sysv python3 curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*
# Loading kernel modules is not possible in a container; skip that unit so the system reports "running".
RUN systemctl mask systemd-modules-load.service
# systemd shuts down cleanly on SIGRTMIN+3, which docker stop then sends.
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
