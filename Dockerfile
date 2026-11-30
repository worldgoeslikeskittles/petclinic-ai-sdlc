# Runtime image for PetClinic. The jar is built by CI (./mvnw package), not inside this Dockerfile:
#   ./mvnw -B package -DskipTests && docker build -t petclinic:<version>-<sha> .
FROM eclipse-temurin:17-jre-noble

RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
ARG JAR_FILE=target/spring-petclinic-*.jar
COPY --chown=app:app ${JAR_FILE} /app/app.jar

USER 10001:10001
EXPOSE 8080
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75 -XX:+ExitOnOutOfMemoryError" \
    APP_ENV=dev
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
