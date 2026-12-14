FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY --from=denoland/deno:bin /deno /usr/local/bin/deno

# The venv belongs to the unprivileged user so the entrypoint can update yt-dlp
RUN useradd --create-home bot \
    && python -m venv /opt/venv \
    && chown -R bot:bot /opt/venv
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
USER bot
WORKDIR /app

COPY requirements.txt .
# --pre only for yt-dlp (nightly), so other packages stay on stable releases
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --upgrade --pre "yt-dlp[default]"

COPY entrypoint.sh .
COPY src ./src

ENTRYPOINT ["sh", "/app/entrypoint.sh"]
