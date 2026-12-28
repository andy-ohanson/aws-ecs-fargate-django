# Deployment and security review

## Application provenance

The original source ZIP and portfolio ZIP contained the same application, Dockerfile, Compose file, entrypoint and requirements. The portfolio attribution points to [CPAN357_Labs](https://github.com/SohailHanif/CPAN357_Labs). The upstream repository has no declared license. The course source, handouts, report, raw captures and task definition are excluded. Confirm the right to share the cropped captures before publication.

The historical application supported registration, login, user-owned movie edits and a REST API. The independent local demo retains a catalog, detail pages, a read-only JSON API and the original health response contract. Staff manage records through Django admin. It has its own schema and migrations. The archived database and the local schema are incompatible.

## Historical deployment

The December 14, 2026 report and portfolio configuration describe this sequence.

1. The Dockerfile used Ubuntu 22.04, a Python virtual environment and an entrypoint that ran migrations before starting Django's development server. The image was tagged `andyohanson/django-ecs:1.0.0` on Docker Hub.
2. Revision 2 used Linux x86-64, Fargate, 1 vCPU, 3,072 MiB memory and `awsvpc` networking. Each task had a separate network interface. The service requested two tasks.
3. The internet-facing ALB listened on HTTP port 80. Its IP target group forwarded traffic to port 8000 and checked `/health/`. The portfolio notes describe public task IPs. The screenshots establish target placement and health but do not establish the final security group rules.
4. The container probe separately used curl against the loopback health endpoint. The archived configuration specifies a 30-second interval, 5-second timeout, three retries and a 60-second start period. These timings apply to the container probe. The target group's timing settings are unknown.
5. The `awslogs` driver sent output to CloudWatch Logs. The [startup excerpt](../evidence/startup.png) shows one stream and the first successful migration. It does not establish that all migrations completed on both tasks.

The original source defaulted to loopback hosts and debug off. Its Compose file enabled debug for local work. The first public-IP request returned HTTP 400. Revision 2 used `DJANGO_ALLOWED_HOSTS=*` and `DJANGO_DEBUG=false`. The report records successful subsequent ALB requests. No live AWS resources or image registry were queried during this review.

## Configuration review

| Area | Historical configuration | Local portfolio version |
| --- | --- | --- |
| Signing key | Predictable development fallback. The task template supplied no key override. | Requires a nonempty runtime key. The build generates a temporary key only for static file collection. |
| Host validation | Revision 2 accepted any host. | Loopback hosts by default. Empty host lists and wildcards fail startup. |
| Debugging | Local Compose enabled debug. ECS disabled it. | Disabled by default. Enable only for isolated debugging. |
| Server and permissions | Development server. The Dockerfile specified no non-root user. | Gunicorn runs as UID and GID 10001. Only the application data directory needs writes. Compose drops capabilities and blocks privilege escalation. |
| Dependencies | Django 4.1, Django REST Framework 3.14.0, asgiref 3.5.2 and sqlparse 0.4.2. | [Seven pinned packages](../requirements.txt) include Django 5.2 LTS, Gunicorn and WhiteNoise. The original Django series is out of support. |
| Storage | SQLite in the container filesystem. | One local SQLite file per container, no volume. The local entrypoint migrates it before serving requests. |

The original health endpoint returned a constant JSON response. This is useful for checking HTTP reachability. It cannot validate database access, session consistency or application writes. A production readiness check should test critical dependencies with bounded timeouts and avoid exposing internal details.

## Production considerations

- **Network access.** Put tasks in private subnets and allow inbound port 8000 only from the ALB security group. Plan outbound connectivity for registry pulls and logs. Terminate TLS at the ALB and redirect public HTTP requests to HTTPS. Limit forwarded-header trust to the proxy.
- **Health checks.** Use explicit application domains. An ALB can send the target's private IP as the Host header. A dedicated proxy route can accept that probe on the health path while enforcing the normal host policy elsewhere. Test this before rollout. [ALB health-check behavior](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html)
- **Identity and secrets.** Separate the execution role used by ECS from the task role used by application code. Grant only required actions. Inject a shared signing key from a managed secret store and rotate any key that used the development fallback. The report does not establish IAM scope.
- **Persistence.** A user created on one replica may be missing on another. Session data and movie edits can diverge, and replacement tasks lose local writes. Use a shared PostgreSQL database with backups, restricted access and TLS. Run migrations as a controlled release step before scaling out. [Fargate ephemeral storage](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-storage.html)
- **Release controls.** Verify the image digest, scan dependencies and the base image, and set log retention. Validate the HTTPS settings before enabling secure cookies and HTTP Strict Transport Security. [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)

The historical evidence shows one successful deployment snapshot. It does not establish failover, load capacity, continuous availability, persistent storage or complete cleanup.
