# Webhooks
- An endpoint must answer with 2xx within 10 seconds. Slower answers are retried, so the same event can arrive more than once.
- Each delivery is signed. After the signing secret is rotated, the receiver must use the new secret or it will reject deliveries.
- Disabled webhooks send nothing and write no error log.
- Deliveries go to the configured URL only. A 200 from a staging URL does not mean production received the event.
