FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM mcr.microsoft.com/devcontainers/python:3.13-trixie

# System libraries: GL/EGL (software rendering) for OpenSCAD, OCP and VTK.
RUN apt-get update && apt-get install -y --no-install-recommends \
        fontconfig fonts-dejavu-core \
        libegl1 libgl1 libgl1-mesa-dri libglu1-mesa libopengl0 \
        libharfbuzz0b libfribidi0 libxkbcommon0 \
        libx11-6 libxcursor1 libxext6 libxft2 libxi6 libxinerama1 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

# OpenSCAD development snapshot. The packaged release (2021.01) lacks the
# Manifold backend, which is dramatically faster. Snapshots are deleted upstream
# after about a year; to update, pick a build from
# https://files.openscad.org/snapshots/ and change both values.
ARG OPENSCAD_VERSION=2026.12.27
ARG OPENSCAD_SHA256=1ba67e45329941e412faffce0dff9e68ab9093773b32b025fa0180956834c66d
RUN cd /opt \
    && curl -fsSL -o openscad.AppImage "https://files.openscad.org/snapshots/OpenSCAD-${OPENSCAD_VERSION}-x86_64.AppImage" \
    && echo "${OPENSCAD_SHA256}  openscad.AppImage" | sha256sum -c - \
    && chmod +x openscad.AppImage \
    && ./openscad.AppImage --appimage-extract >/dev/null \
    && mv squashfs-root openscad \
    && chmod -R a+rX openscad \
    && rm openscad.AppImage \
    && printf '#!/bin/sh\nexec /opt/openscad/AppRun "$@"\n' > /usr/local/bin/openscad \
    && chmod +x /usr/local/bin/openscad

# BOSL2: beams, threads, rounding, attachments. Use: include <BOSL2/std.scad>
ARG BOSL2_COMMIT=e3d33174a6c971cccd78fd3d7913c18387b89a43
RUN mkdir -p /opt/openscad-libs/BOSL2 \
    && curl -fsSL "https://github.com/BelfrySCAD/BOSL2/archive/${BOSL2_COMMIT}.tar.gz" \
       | tar -xz --strip-components=1 -C /opt/openscad-libs/BOSL2

COPY --from=uv /uv /uvx /usr/local/bin/

# The venv lives outside the workspace so the bind mount doesn't hide it.
ENV OPENSCADPATH=/opt/openscad-libs \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH

RUN install -d -o vscode -g vscode /opt/venv /opt/project
USER vscode
COPY --chown=vscode:vscode pyproject.toml uv.lock /opt/project/
RUN cd /opt/project && uv sync --locked --no-cache

# Claude Code is installed by postCreateCommand. ~/.claude is a volume; creating
# it here gives the volume the right owner. CLAUDE_CONFIG_DIR keeps .claude.json
# in the volume too.
RUN mkdir -p /home/vscode/.claude /home/vscode/.local/bin
ENV CLAUDE_CONFIG_DIR=/home/vscode/.claude \
    PATH=/home/vscode/.local/bin:$PATH
