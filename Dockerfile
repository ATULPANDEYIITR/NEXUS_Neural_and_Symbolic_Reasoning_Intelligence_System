FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY nexus ./nexus

RUN useradd --create-home --uid 10001 nexus \
    && chown -R nexus:nexus /app

USER nexus
ENTRYPOINT ["python", "-m", "nexus"]
CMD ["demo"]
