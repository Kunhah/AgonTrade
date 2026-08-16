# UptimeRobot — external uptime monitoring

Netdata watches the VPS *from the inside*. UptimeRobot watches it *from
the outside*. Both are necessary: a kernel panic kills Netdata's ability
to alert you, but UptimeRobot will still notice the box is down.

## Free-tier setup (good enough for now)

Sign up at https://uptimerobot.com and create three monitors:

| Name | Type | URL | Interval | Notes |
| --- | --- | --- | --- | --- |
| EQ — frontend | HTTPS keyword | `https://epochalquant.cloud/health` | 5 min | keyword: `ok` |
| EQ — backend API | HTTPS keyword | `https://api.epochalquant.cloud/health` | 5 min | keyword: `ok` |
| EQ — agent (optional) | HTTPS keyword | `https://agent.epochalquant.cloud/health` | 5 min | keyword: `ok` |

Notification channels (configure under "My Settings → Alert Contacts"):

- Email (mandatory, set first)
- Discord webhook (recommended — same channel as Netdata)
- SMS (paid, but worth it for the API endpoint)

## What this catches that Netdata won't

- The VPS has crashed
- Traefik is down or misrouting
- Let's Encrypt cert expired (UptimeRobot fails on bad TLS)
- DNS broke
- Hostinger network is having a bad day

## Status page (optional, free)

UptimeRobot can publish a public status page at
`https://stats.uptimerobot.com/<your-id>` that pulls from these
monitors. Useful when a customer asks "is it down or is it me?".
