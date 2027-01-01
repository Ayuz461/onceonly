FROM python:3.13-slim

WORKDIR /app

COPY pyproject.toml .
COPY server ./server
RUN pip install --no-cache-dir .

# Do not run the app as root.
RUN useradd --create-home app
USER app

# The commit ID this image was built from. /health reports it.
ARG COMMIT=dev
ENV COMMIT=$COMMIT

EXPOSE 8000
CMD ["uvicorn", "server.api:app", "--host", "0.0.0.0", "--port", "8000"]
