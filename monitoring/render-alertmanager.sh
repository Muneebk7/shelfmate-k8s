#!/bin/sh
# Points alert emails at the author of the latest commit. Needs SMTP_USER and SMTP_PASSWORD.
set -eu
here=$(dirname "$0")
ALERT_TO=$(git -C "$here" log -1 --pretty=%ae)
echo "$ALERT_TO" | grep -Eq "^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+$" || { echo "Unusable author email" >&2; exit 1; }
export ALERT_TO
umask 077
envsubst < "$here/alertmanager.yml.tpl" > /opt/monitoring/alertmanager/alertmanager.yml
echo "Alert emails now go to the latest commit's author"
