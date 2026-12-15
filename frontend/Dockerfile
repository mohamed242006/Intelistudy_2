# Frontend image (Next.js production build). Built from frontend/: docker compose build frontend
FROM node:22-slim

ENV NEXT_TELEMETRY_DISABLED=1

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build && chown -R node:node /app

USER node
EXPOSE 3000
# INTELLISTUDY_API_ORIGIN (the backend, server-side only) is set by docker-compose.yml at runtime
CMD ["node_modules/.bin/next", "start", "-H", "0.0.0.0", "-p", "3000"]
