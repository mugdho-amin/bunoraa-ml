# Hugging Face ZeroGPU Deployment Guide

> **⚠️ Note:** This guide details how to deploy bunoraa-ml on Hugging Face Spaces using the **Gradio SDK** and **ZeroGPU** hardware. 

## 1. Space Configuration

Hugging Face Spaces ZeroGPU allows you to run GPU-intensive ML tasks without paying for a dedicated GPU. However, ZeroGPU spaces **must** use the Gradio SDK.

### Steps to Deploy:
1. **Create Space:** Create a new Space on Hugging Face.
2. **Select SDK:** Choose **Gradio** as the Space SDK (Docker spaces do NOT support ZeroGPU).
3. **Select Hardware:** Choose **ZeroGPU**.
4. **Upload Files:** Push the contents of your local `bunoraa-ml/` directory to the Space's repository.

## 2. Code Adjustments for ZeroGPU

ZeroGPU spaces dynamically allocate GPU resources. To utilize the GPU, your inference functions must be decorated with `@spaces.GPU`.

*   **Entrypoint:** The Space will execute `app.py`.
*   **Dependencies:** `gradio` and `spaces` have been added to `requirements.txt`.
*   **FastAPI Integration:** The existing FastAPI application is mounted inside the Gradio application via `gr.mount_gradio_app(fastapi_app, demo, path="/ui")`. The API is accessible at the root `/` and the Gradio UI at `/ui`.

## 3. Communication with the Backend

**Important Limitations of Gradio Spaces:**
Gradio Spaces expose a single HTTP port (7860). This means the **gRPC server (port 50051) will NOT be accessible externally**. 

To connect `bunoraa-backend` to this ZeroGPU Space, you must use one of the following methods instead of gRPC:

*   **REST API:** Call the FastAPI endpoints directly over HTTP. You will need to implement REST endpoints in `app/api/v1/api.py` that wrap the existing inference logic.
*   **Gradio Client:** Use the `gradio_client` library in the backend to call the `@spaces.GPU` decorated Gradio interface functions.

Example using `gradio_client` in the backend:
```python
from gradio_client import Client

client = Client("your-username/bunoraa-ml")
result = client.predict(
    user_query="product idea",
    api_name="/predict"
)
```

## 4. Best Practices for ZeroGPU

*   **GPU Initialization:** The GPU is only allocated when a `@spaces.GPU` function is executed. Avoid putting heavy model loading code inside the decorated function if possible, or expect a cold start on the first request.
*   **Secrets:** Use Hugging Face Space Secrets for `.env` variables.
*   **Quotas:** Free users have a limited quota for ZeroGPU usage. Monitor your usage in the HF dashboard.
