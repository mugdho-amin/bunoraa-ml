# Hugging Face Distributed Deployment Guide (Path A)

You have chosen the high-performance distributed architecture. This guide explains how to set up your two independent Hugging Face Spaces.

## 1. Space One: `bunoraa-ml` (The ML Service)

### Steps:
1.  **Create Space:** Create a new Docker-based Space on Hugging Face.
2.  **Upload Files:** Push the **contents** of your local `bunoraa-ml/` directory to the root of this Space's repository.
3.  **Hugging Face Config:** HF will detect the `Dockerfile` and start the service on port `7860`.
4.  **Note the URL:** Once running, copy your Space URL (e.g., `user-bunoraa-ml.hf.space`).

---

## 2. Space Two: `bunoraa-backend` (The Main Backend)

### Steps:
1.  **Create Space:** Use your existing backend Space.
2.  **Upload Files:** Push the **contents** of your local `bunoraa-backend/` directory to the root of this Space's repository.
3.  **Bridge Configuration:** Go to **Settings > Variables and Secrets** in this Space and add:
    *   `ML_GRPC_HOST`: `your-username-bunoraa-ml.hf.space` (The URL you copied above, no `https://`)
    *   `ML_GRPC_PORT`: `443`
    *   `ML_ENABLED`: `True`
    *   `REDIS_URL`: (Set your shared Redis URL here)

---

## 3. How the Bridge Works
*   **Data Collection:** When a user views a product on the backend, the `EventBus` pushes a message to the shared Redis.
*   **Inference (gRPC):** When the backend needs a recommendation or a chat reply, it calls the `ML_GRPC_HOST` over port `443`.
*   **Robustness:** If the ML Space is down, the backend's **Circuit Breaker** will trip, and the site will use local rule-based fallbacks (Top rated products) instead of crashing.

---

## 4. Local Development vs. Production
*   **Local:** Use `docker compose up`. It uses the root `docker-compose.yml` to connect them via the internal `ml_service` hostname.
*   **Production (HF):** Use the URLs provided by Hugging Face as configured in step 2.

---
*Architecture finalized and bridge-ready.*
