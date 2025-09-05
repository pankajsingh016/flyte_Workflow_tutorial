# Use the official Python image as a base, as Flyte is Python-native.
FROM python:3.11-slim

# Set working directory inside the container.
WORKDIR /app

# Install curl and jq for downloading and installing flytectl.
RUN apt-get update && apt-get install -y curl jq \
    && rm -rf /var/lib/apt/lists/*

# Install Flytectl and add it to the PATH.
# The `curl | bash` command installs the binary to /app/bin.
# We then move it to a more standard location.
RUN curl -sL https://ctl.flyte.org/install | bash \
    && mv /app/bin/flytectl /usr/local/bin/flytectl

# Set up poetry for dependency management.
ENV POETRY_HOME="/opt/poetry" \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1 \
    PATH="$POETRY_HOME/bin:$PATH"

# Copy the poetry configuration files and install dependencies.
# This must happen before 'poetry install' so the files are present.
COPY pyproject.toml poetry.lock ./

# Install Poetry and project dependencies in a single layer.
# We use the full path to the 'poetry' binary and the correct flags for production dependencies and to skip the root package.
RUN curl -sSL https://install.python-poetry.org | python3 - \
    && /opt/poetry/bin/poetry install --only main --no-root \
    && /opt/poetry/bin/poetry run pip install python-dotenv numpy

# Copy the entire project into the container.
COPY . .

# PACKAGE THE WORKFLOW INSIDE THE CONTAINER
# This is crucial. It guarantees a valid flyte-package.tgz file.
RUN /opt/poetry/bin/poetry run pyflyte --pkgs weather_flyte_project package -f --in-container-source-path /app

# Set the entry point to be a shell for running subsequent commands
ENTRYPOINT ["/bin/bash"]