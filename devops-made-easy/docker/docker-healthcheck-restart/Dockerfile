FROM nginx:1.30-alpine-slim

# A small page for the health check to request.
RUN echo ok > /usr/share/nginx/html/healthz

# Check every 5 s; every 1 s during the first 10 s; unhealthy after 3 failures in a row.
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --start-interval=1s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
