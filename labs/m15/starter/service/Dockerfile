# Pinned to a patch release, so a rebuild next month starts from the same Python.
FROM python:3.13.18-slim
# The tool passes the version in, and the service reports it on /healthz.
ARG APP_VERSION=unset
ENV APP_VERSION=$APP_VERSION PYTHONUNBUFFERED=1
WORKDIR /app
COPY app.py .
EXPOSE 8000
# Do not run the service as root.
USER nobody
CMD ["python", "app.py"]
