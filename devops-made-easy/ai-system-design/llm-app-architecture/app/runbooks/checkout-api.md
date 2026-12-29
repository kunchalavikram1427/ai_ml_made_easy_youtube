# checkout-api

## Overview
checkout-api takes card payments from the web shop and the mobile app. The Payments team owns it. It listens on port 8443 and runs six replicas in each region. Its dashboard is the Grafana board "Checkout API", and its on-call channel is #payments-oncall.

## Upstream timed out
When nginx logs "upstream timed out" for /pay, the slow part is almost always the card provider, not checkout-api itself. Open the provider's status page before you change anything. Do not raise the provider timeout above 8 seconds: a longer wait only holds more connections open while customers retry. Adding replicas does not help either.

## Connection refused
"Connection refused" from nginx means no checkout-api pod is listening. Check whether the pods are crash-looping with kubectl get pods -n payments. The usual cause is a missing secret after a config change. Roll back the last config change first and investigate afterwards.

## Card declines
A sudden rise in declined cards is a business alert, not an outage. If more than 15 percent of payments are declined for ten minutes, tell the Payments product manager in #payments-business. Do not restart anything: declines come from the banks.

## Canary deploys
Every checkout-api release starts as a canary that takes 10 percent of traffic for 15 minutes. The pipeline promotes it only if the error rate of the canary stays below 1 percent. A failed canary rolls itself back; you do not need to act unless it fails twice in a row.
