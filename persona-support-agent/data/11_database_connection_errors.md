# Database Integration: Connection Error Troubleshooting

## Error: "Connection refused" or "ETIMEDOUT"
- Confirm the database host allows inbound connections from our platform's
  static egress IP ranges (Dashboard > Developer > Network > Egress IPs).
  Most managed databases (RDS, Cloud SQL, etc.) block all traffic by
  default until an IP is allowlisted.
- Confirm the port matches the engine default unless customized:
  PostgreSQL 5432, MySQL 3306, MongoDB 27017.
- If using a private VPC database, a Site-to-Site VPN or PrivateLink
  connection must be configured separately — see the Enterprise Networking
  documentation.

## Error: "SSL required" or "SSL handshake failed"
Most managed database providers require SSL/TLS for external connections.
Set `sslmode=require` (PostgreSQL) or `ssl=true` (MySQL) in your connection
string. If your provider uses a custom CA certificate, upload it under
Dashboard > Integrations > Database > SSL Certificate.

## Error: "Too many connections"
Our integration uses a connection pool (default max size: 10 per
integration). If your database's own `max_connections` setting is lower
than the combined pool size of your integration plus your application's
own connections, new connections will be rejected. Either raise
`max_connections` on the database side or lower our pool size under
Integration Settings > Advanced > Pool Size.

## Internal Error 500 During Sync
This generally indicates a schema mismatch — for example, a column our
sync expects (based on the last schema scan) was renamed or dropped.
Trigger a manual schema re-scan under Integration > Actions > Re-scan
Schema, then retry the sync.

## Diagnosing Further
Full sync logs, including the specific failing query (with parameters
redacted), are available under Integration > Logs for the last 30 days.
