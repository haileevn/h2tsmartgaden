FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG API_INTERNAL_URL=http://api:8000
ENV API_INTERNAL_URL=$API_INTERNAL_URL
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build
FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 API_INTERNAL_URL=http://api:8000 HOSTNAME=0.0.0.0
RUN addgroup -S h2t && adduser -S h2t -G h2t
COPY --from=build --chown=h2t:h2t /app/.next/standalone ./
COPY --from=build --chown=h2t:h2t /app/.next/static ./.next/static
COPY --from=build --chown=h2t:h2t /app/public ./public
USER h2t
EXPOSE 3000
CMD ["node","server.js"]
