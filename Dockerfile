# ==============================================================================
# Stage 1: Frontend builder (non-root node user, pinned Trixie + npm 11.21.3)
# ==============================================================================
FROM node:24.22.3-trixie-slim@sha256:4d00acb4bcc42c454c4eb801526f7ad7f772ea3bd4fd168c5cc2e384abcbb9d4 AS frontend-builder

RUN npm install -g npm@11.21.3 && \
    node -e "const u = require('/usr/local/lib/node_modules/npm/node_modules/undici/package.json').version; const b = require('/usr/local/lib/node_modules/npm/node_modules/brace-expansion/package.json').version; if (u !== '6.29.1' || b !== '5.0.12') { throw new Error('Unexpected npm bundled versions: undici=' + u + ' brace-expansion=' + b); }" && \
    npm cache clean --force && \
    rm -rf /root/.npm

WORKDIR /app/frontend
RUN chown -R node:node /app

USER node

COPY --chown=node:node frontend/package.json frontend/package-lock.json ./
RUN npm ci && npm cache clean --force

COPY --chown=node:node frontend/ ./
RUN npm run build

# ==============================================================================
# Stage 2: Backend dependency builder (isolated /opt/venv, pip stripped)
# ==============================================================================
FROM python:3.13.18-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS backend-builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

COPY backend/requirements.txt ./backend/requirements.txt

RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir -r backend/requirements.txt && \
    /opt/venv/bin/pip check && \
    /opt/venv/bin/python -m pip uninstall -y pip && \
    rm -rf /opt/venv/bin/pip* \
           /opt/venv/lib/python3.13/site-packages/pip \
           /opt/venv/lib/python3.13/site-packages/pip-*.dist-info \
           /opt/venv/lib/python3.13/site-packages/setuptools* \
           /opt/venv/lib/python3.13/site-packages/wheel*

# ==============================================================================
# Stage 3: Production runtime (non-root appuser, no pip/ensurepip/node)
# ==============================================================================
FROM python:3.13.18-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    APP_ENV=hosted \
    MODEL_MODE=mock \
    DEBUG=false \
    HOST=0.0.0.0 \
    PORT=8000

# Minimal shared libraries for opencv-python-headless plus targeted Debian security updates
RUN apt-get update && \
    apt-get install -y --no-install-recommends libglib2.0-0 libgomp1 && \
    apt-get install -y --no-install-recommends --only-upgrade \
        libzstd1 passwd login.defs && \
    for pkg_spec in \
        "libzstd1:1.5.7+dfsg-1+deb13u1" \
        "passwd:1:4.17.4-2+deb13u1" \
        "login.defs:1:4.17.4-2+deb13u1"; do \
        pkg="${pkg_spec%%:*}"; \
        min_ver="${pkg_spec#*:}"; \
        actual_ver="$(dpkg-query -W -f='${Version}' "$pkg")" || exit 1; \
        dpkg --compare-versions "$actual_ver" ge "$min_ver" || { \
            echo "Security version check failed for $pkg: $actual_ver < $min_ver" >&2; \
            exit 1; \
        }; \
    done && \
    rm -rf /var/lib/apt/lists/* && \
    python -m pip uninstall -y pip && \
    rm -rf /usr/local/bin/pip* \
           /usr/local/lib/python3.13/ensurepip \
           /usr/local/lib/python3.13/site-packages/pip* \
           /root/.cache/pip

WORKDIR /app

# Copy validated virtual environment and runtime application files (root-owned, read-only to appuser)
COPY --from=backend-builder /opt/venv /opt/venv
COPY backend/__init__.py ./backend/__init__.py
COPY backend/config.py ./backend/config.py
COPY backend/main.py ./backend/main.py
COPY backend/start.py ./backend/start.py
COPY backend/routes ./backend/routes
COPY backend/schemas ./backend/schemas
COPY backend/services ./backend/services
COPY backend/mocks ./backend/mocks

# Copy only compiled frontend static assets from Stage 1
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Create non-root runtime user and ensure writable /tmp permissions
RUN addgroup --system appuser && \
    adduser --system --ingroup appuser --no-create-home appuser && \
    chmod 1777 /tmp

USER appuser

EXPOSE 8000

CMD ["python", "-m", "backend.start"]
