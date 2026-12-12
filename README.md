# fermi-django

Django REST backend of **[fermi.uz](https://fermi.uz)**, the official website of a university in Uzbekistan. It serves the content, forms and admin API for a trilingual (Uzbek, Russian, English) public site and its staff admin panel. Built and run by me.

## What it does

- **Content management:** news and galleries, departments and faculties, staff profiles, menus, static CMS pages, video gallery, class schedules, a virtual library of documents
- **Search:** every word must match in any order, titles rank before excerpts
- **Forms:** contest applications and a virtual reception with file attachments
- **Editable interface texts:** about 1,800 texts per language can be changed from the admin panel in uz, ru and en; blank languages fall back to the built-in wording
- **Admin API:** a staff panel API with JWT authentication
- **Telegram bot** integration

## Stack

- Python 3.13, Django, Django REST Framework, SimpleJWT
- PostgreSQL 16+, Redis (cache and rate limiting)
- gunicorn and WhiteNoise, behind nginx with TLS
- pytest and pytest-django
- TypeScript frontend in [frontend/](frontend/)

## Repository layout

- apps/ : Django apps (accounts, admin_api, content, news, departments, faculties, documents, forms, media_lib, menu, schedule, search, site_settings, telegram_bot, video and others)
- config/ : Django settings and URLs
- deploy/ : systemd units, backup script and environment examples
- docs/ : project documentation
- frontend/ : the public website
- scripts/ : content and maintenance scripts

## Engineering notes

- **CI:** GitHub Actions runs backend tests against real PostgreSQL and Redis, and a frontend typecheck and build
- **Resilience:** if Redis is down the site keeps working, because the cache holds only rate-limit counters
- **Private uploads:** documents that visitors attach (passport scans, CVs) are never served publicly. Staff open them through signed links that expire after 15 minutes
- **Security:** the Django admin is closed by default, HSTS is enabled in production, a SQL injection review was done and its follow-ups fixed, and dependencies are kept patched
- **Performance:** N+1 queries fixed in the menu and content endpoints, and a Lighthouse pass for layout shift and accessibility on the frontend
- **Operations:** production deploy with systemd services and nginx, and nightly PostgreSQL backups through a systemd timer with 14-day retention

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for the full production guide: server prerequisites, first deployment, seeding content, backups, updates and verification.

## Running tests

    pip install -r requirements.txt
    pytest
