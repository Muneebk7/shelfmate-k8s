# Rendered by render-alertmanager.sh; no address or password is stored in the repository.
global:
  smtp_smarthost: smtp.gmail.com:587
  smtp_from: '${SMTP_USER}'
  smtp_auth_username: '${SMTP_USER}'
  smtp_auth_password: '${SMTP_PASSWORD}'

route:
  receiver: committer
  group_by: [alertname]
  group_wait: 10s
  group_interval: 1m
  repeat_interval: 1h

receivers:
  - name: committer
    email_configs:
      - to: '${ALERT_TO}'
        send_resolved: true
