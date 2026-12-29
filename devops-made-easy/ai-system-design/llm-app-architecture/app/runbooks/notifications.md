# Notifications

## Email bounces
notify-gateway sends order emails through the mail provider. If more than 5 percent of emails bounce in an hour, pause marketing email in the flag service; order emails keep going. The Messaging team, in #messaging-oncall, checks the sending domain's reputation.

## SMS provider failover
When the main SMS provider fails, switch to the backup provider by setting the flag sms.provider to backup. Text messages then go out again within a minute. Switch back only after the main provider has been healthy for one hour.

## Message limits
A customer gets at most 5 text messages per hour and 20 per day. Messages over the limit are dropped and counted on the "Notifications" dashboard. Do not raise the limit to fix a complaint; a burst usually means a loop in the code that sends them.
