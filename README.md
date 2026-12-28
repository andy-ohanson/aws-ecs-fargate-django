# Django on AWS ECS Fargate

[![Django and container checks](https://github.com/andy-ohanson/aws-ecs-fargate-django/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/andy-ohanson/aws-ecs-fargate-django/actions/workflows/ci.yml)

I containerized a Django movie application and deployed it on Amazon Elastic Container Service (ECS) with Fargate. An internet-facing Application Load Balancer (ALB) routed requests to **two healthy tasks in two Availability Zones**. I investigated an HTTP 400 response, revised the task configuration and verified the application through the load balancer.

[Service status](evidence/service.png) · [Healthy targets](evidence/target-health.png) · [Zone placement](evidence/zones.png) · [Health response](evidence/health.png)

The December 2026 AWS lab used a course application. The screenshots and architecture below document that deployment. This repository contains an [independently developed Django demo](docs/deployment.md#application-provenance) with its own schema and container configuration. GitHub Actions tests the demo on a temporary Ubuntu runner without deploying to AWS.

## Historical AWS architecture

```mermaid
flowchart LR
    Client["Browser"] -->|"HTTP 80"| ALB["Application Load Balancer"]
    ALB --> TG["IP target group"]
    TG -->|"HTTP 8000 /health/"| A["Fargate task A · us-east-1a"]
    TG -->|"HTTP 8000 /health/"| B["Fargate task B · us-east-1b"]
    Image["Docker Hub · 1.0.0"] -.-> A
    Image -.-> B
    A --> DB1[("Local SQLite A")]
    B --> DB2[("Local SQLite B")]
    A --> Logs["CloudWatch Logs"]
    B --> Logs
```

The diagram describes the historical deployment. Each task had its own database. The target group checked `/health/` on port 8000 and routed application traffic to healthy targets. The container also had its own loopback probe.

## Quick start for the independent demo

From the repository root, use Docker with the Compose v2 plugin, Python 3.12 and an available local port 8000. Generate a key for this shell session. The example file lists the supported settings without a secret.

**PowerShell**

```powershell
$env:DJANGO_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Bash**

```bash
export DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
```

**Both shells**

```sh
docker compose config --quiet
docker compose up --build --wait
curl -fsS http://127.0.0.1:8000/health/
```

In Windows PowerShell, use `curl.exe`. Expect `{"status": "healthy", "service": "django-imdb"}`. Open [the catalog](http://127.0.0.1:8000/) or [the read-only API](http://127.0.0.1:8000/api/movies/). Both start empty. To add a sample movie, run `docker compose exec django python manage.py createsuperuser` and sign in at `/admin/`.

Run `docker compose down` before closing the shell. This removes the container and its SQLite database. The local build uses no AWS services.

## Historical deployment results

| Step | What I checked | Historical evidence |
| --- | --- | --- |
| Package | ECS revision 2 referenced Docker Hub image `andyohanson/django-ecs:1.0.0` on port 8000. | [Task configuration](evidence/image.png) |
| Deploy | The service reached 2 desired, 2 running and 0 pending tasks. The deployment status was Success. | [Service overview](evidence/service.png) |
| Route | The IP target group showed 2 healthy and 0 unhealthy targets. One task ran in each of `us-east-1a` and `us-east-1b`. | [Counts](evidence/target-health.png) · [Placement](evidence/zones.png) |
| Observe | CloudWatch recorded startup, migration processing and a successful initial content-types migration. | [Startup logs](evidence/startup.png) |
| Verify | The ALB served the movie page and the health endpoint returned the expected JSON. | [Application](evidence/application.png) · [Health](evidence/health.png) |

## Demo verification

**10/10 Django tests passed** locally on Windows and again on Ubuntu in GitHub Actions. The [Ubuntu job](https://github.com/andy-ohanson/aws-ecs-fargate-django/actions/runs/52364656941/job/161965138426) validated Docker Compose, built the image and started the container. The container reached healthy status and ran as **non-root UID 10001**.

The smoke tests confirmed that `/health/` returned healthy JSON, the homepage displayed the movie catalog and `/api/movies/` returned an empty list on a fresh database. [Detailed verification](docs/verification.md)

## Troubleshooting

- **HTTP 400.** The first public-IP request failed. Revision 2 disabled debug mode and allowed all hosts. Requests then succeeded. This is consistent with host validation, but the report contains no error log proving the cause. The [captured settings](evidence/settings.png) show the lab workaround. The local version rejects wildcards.
- **Unhealthy target.** Check that the process listens on port 8000, that the health path includes the trailing slash and that the target permits traffic from the ALB. An ALB health probe can send the target's private IP as its Host header. [AWS troubleshooting guide](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html)
- **Startup fails locally.** Verify the key is set in the current shell, check `docker compose logs django` and confirm that port 8000 is free. The entrypoint exits if migrations fail.

## Security and persistence

The original lab used HTTP, a development server, a predictable fallback key and a wildcard host list. The local version uses Gunicorn, a required runtime key, explicit hosts, debug off by default and a non-root container user. It still serves plain HTTP on loopback.

Two tasks can return different records because each writes to its own SQLite file. Task replacement can discard the data. For a production service, use a shared persistent database such as Amazon RDS for PostgreSQL, manage secrets centrally and limit task ingress to the ALB. A healthy endpoint only confirms that the web process responds.

[Deployment and security review](docs/deployment.md) · [Local checks and limitations](docs/verification.md) · [CI workflow](.github/workflows/ci.yml)
