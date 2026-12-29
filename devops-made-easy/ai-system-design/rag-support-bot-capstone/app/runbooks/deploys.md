# Deploys

## Release train
Services ship on the release train every Tuesday and Thursday at 11:00. A change must be merged by 09:00 that day to make the train. Anything later waits for the next one.

## Deploy freeze
No production deploys from Friday 16:00 to Monday 09:00, and none during the two weeks of the year-end sale. An urgent fix during a freeze needs approval from the duty director, asked for in #release-desk. Bug fixes for an active incident are allowed without approval if the incident commander agrees.

## Rollback
If error rates or latency rise after a release, roll back first and investigate afterwards. Run shopctl rollback with the service name; it restores the previous version in about two minutes. Post the rollback in #release-desk so the next train does not ship the same change.

## Feature flags
New behaviour ships behind a feature flag that starts switched off. Flags live in the flag service, and anyone on the owning team can turn one on for a percentage of users. Remove a flag within 30 days of turning it on for everyone.
