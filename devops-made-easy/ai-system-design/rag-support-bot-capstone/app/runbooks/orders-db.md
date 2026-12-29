# orders-db

## Overview
orders-db is the PostgreSQL 18 cluster behind orders and invoices: one primary and two read replicas. The Database team owns it, and its on-call channel is #dba-oncall. Reports and the admin pages read from the replicas; everything that writes goes to the primary.

## Disk above 90 percent
When the data disk on the primary passes 90 percent, page the DBA on-call through #dba-oncall at once. Never delete files in the WAL directory to free space: the database cannot recover without them. The DBA can extend the volume online in about ten minutes.

## Replication lag
If a replica falls more than 30 seconds behind the primary, take it out of the read pool with shopctl db drain-replica. Reports then read from the other replica. Lag usually comes from a long report query; the DBA on-call can cancel it.

## Slow queries
Queries slower than two seconds are logged to the "orders-db slow log" dashboard. A sudden wave of slow queries after a release usually means a missing index. Ask the team that shipped the release to check its migrations before you touch database settings.

## Backups
A full backup runs every night at 02:00 UTC and is kept for 35 days. Point-in-time recovery covers the last seven days. A restore drill runs on the first Wednesday of every month, and its report goes to #dba-oncall.
