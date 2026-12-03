FROM node:20-alpine AS build
WORKDIR /app
COPY evolution-manager-v2/package.json evolution-manager-v2/package-lock.json ./
RUN npm ci --ignore-scripts
COPY evolution-manager-v2/src ./src
COPY evolution-manager-v2/public ./public
COPY evolution-manager-v2/tsconfig.json evolution-manager-v2/tsconfig.app.json evolution-manager-v2/tsconfig.node.json evolution-manager-v2/vite.config.ts evolution-manager-v2/index.html evolution-manager-v2/components.json ./
COPY Docker/manager-source.patch /tmp/manager-source.patch
# shortcut: the Manager submodule is read-only here; move these compile fixes upstream when write access is available.
RUN apk add --no-cache patch && patch -p1 -d /app < /tmp/manager-source.patch
RUN npm run build

FROM node:20-alpine AS runtime
WORKDIR /app
RUN npm install --global serve@14
COPY --from=build /app/dist ./dist
EXPOSE 3000
CMD ["serve", "-s", "dist", "-l", "3000"]
