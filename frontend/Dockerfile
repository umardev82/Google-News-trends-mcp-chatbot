# =============================================================================
# Frontend Dockerfile — Multi-stage build (React build → Nginx serve)
# =============================================================================
#
# Stage 1 (build): Install dependencies and build the React app
# Stage 2 (serve): Copy built files to Nginx for production serving
#
# This approach:
#   - Keeps the final image small (~25MB vs ~1GB with Node.js)
#   - Separates build dependencies from runtime
#   - Uses Nginx for efficient static file serving
# =============================================================================

# -- Stage 1: Build the React application --
FROM node:20-alpine AS build

WORKDIR /app

# Accept build argument for API URL
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL

# Install dependencies first (Docker layer caching)
COPY package.json package-lock.json* ./
RUN npm install

# Copy source code and build
COPY . .
RUN npm run build

# -- Stage 2: Serve with Nginx --
FROM nginx:alpine

# Copy custom Nginx config
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built React app from Stage 1
COPY --from=build /app/dist /usr/share/nginx/html

# Expose port 80 (Nginx default)
EXPOSE 80

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
