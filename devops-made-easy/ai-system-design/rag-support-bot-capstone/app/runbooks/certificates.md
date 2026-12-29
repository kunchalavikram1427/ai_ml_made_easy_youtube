# Certificates

## Renewal
Public certificates renew automatically 30 days before they expire. The renewal job runs every night and posts its result to #platform-alerts. A failed renewal raises an alert after two failed nights in a row.

## Expired certificate
If customers see a browser warning about the certificate, do not issue a certificate by hand. Rerun the renewal job with shopctl certs renew and check #platform-alerts for its result. A certificate issued by hand is not tracked, so nothing would renew it next time.

## Internal certificates
Services talk to each other over mutual TLS with certificates from the internal CA. These certificates last 24 hours and the service mesh rotates them on its own. A "certificate expired" error between two services means the mesh sidecar is stuck; restart the pod.
