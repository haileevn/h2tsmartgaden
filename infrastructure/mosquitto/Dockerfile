FROM eclipse-mosquitto:2.0.21
# Coolify may keep source files in a build container rather than on the Docker host.
# Ship broker configuration inside the image; only persistent data uses volumes.
COPY --chown=1883:1883 mosquitto.production.conf /mosquitto/config/mosquitto.conf
