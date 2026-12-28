# Verification record

## Original deployment evidence

Eight PNG excerpts were extracted from the December 2026 report. Cropping removed account banners, browser addresses, resource identifiers, network addresses, log stream IDs and unrelated desktop content. The retained pixels were compared with the report images. The application and health excerpts omit the browser address, so the report provides the ALB context.

| Report page | Excerpts | What they establish |
| --- | --- | --- |
| 3 | [Image](../evidence/image.png) and [settings](../evidence/settings.png) | Image tag, container port, wildcard hosts and debug off |
| 4 | [Service](../evidence/service.png) | Revision 2, two running tasks and successful deployment |
| 5 | [Target health](../evidence/target-health.png) and [zones](../evidence/zones.png) | Two healthy targets, zero unhealthy and distinct zones |
| 6 | [Startup](../evidence/startup.png) | Migration startup and one successful migration entry |
| 7 | [Application](../evidence/application.png) and [health](../evidence/health.png) | Rendered home page and JSON response |

## Local checks on 28 December 2026

The independent demo ran on Windows with Python 3.12.3 and Django 5.2.20. A temporary environment supplied a generated key. The checks used an empty local SQLite database and Django's isolated test database.

| Check | Observed result |
| --- | --- |
| Dependency versions and `pip check` | All seven pins matched. No broken requirements reported. |
| Django system and migration checks | No system issues or pending model changes. Migrations applied and a second run found nothing pending. |
| Static files | 154 files collected. |
| [Django tests](../catalog/tests.py) | 10 passed. Tests cover the JSON contract without database access, host rejection, missing key, HTTP methods, catalog and API behavior, and admin access. |
| In-process WSGI requests | HTTP 200 for `/`, `/health/`, `/api/movies/` and the admin stylesheet. The health payload matched the report and the API returned an empty list. |
| Docker and workflow review | Compose passed the [official schema](https://github.com/compose-spec/compose-spec/blob/main/schema/compose-spec.json). Parsed the Dockerfile and workflow YAML. Checked copy sources, non-root user, port binding, health-check syntax and shell line endings. |

Django's `check --deploy` reported four warnings for the local HTTP setup. HSTS, HTTPS redirection and secure-only session and CSRF cookies were unset. These remain production requirements. Docker was unavailable, so Compose CLI validation, image build, Gunicorn startup and container smoke tests remain unverified. The GitHub Actions workflow has not run.

## Repeat the Python checks without Docker

Use an isolated Python 3.12 environment from the repository root. In PowerShell, create and activate the environment with the following commands.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
$env:DJANGO_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
New-Item -ItemType Directory -Force var
```

For Bash, use these commands instead.

```bash
python3 -m venv .venv
source .venv/bin/activate
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
mkdir -p var
```

Then run the same checks in either shell.

```sh
python -m pip install -r requirements.txt
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py test -v 2
python manage.py check --deploy
```

The local database, collected assets and environment are ignored by Git. Use a fresh directory for a clean run.
