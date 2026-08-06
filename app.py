import os
import gradio as gr
import spaces
from app.main import app as fastapi_app
from app.grpc_server import server as grpc_server
import threading
from app.core.config import settings

# This dummy function demonstrates how to use ZeroGPU decorators.
# In a real scenario, you would wrap your ML model inference functions with @spaces.GPU
@spaces.GPU
def generate_recommendations(user_query: str):
    # Dummy processing
    return f"ZeroGPU processed recommendation for: {user_query}"

# Define the Gradio interface
demo = gr.Interface(
    fn=generate_recommendations,
    inputs=gr.Textbox(label="User Query", placeholder="Enter a product you like..."),
    outputs=gr.Textbox(label="Recommendations"),
    title="Bunoraa ML - ZeroGPU Enabled",
    description="This is the Gradio interface for Bunoraa ML running on Hugging Face ZeroGPU."
)

# Start gRPC in the background if enabled
# Note: Hugging Face Spaces won't expose this port externally, so external services
# must use the FastAPI routes or the Gradio Client API over HTTP (port 7860).
if settings.START_GRPC_IN_API:
    def start_grpc():
        try:
            grpc_server.serve()
        except Exception as e:
            print(f"Failed to start gRPC server: {e}")
            
    grpc_thread = threading.Thread(target=start_grpc, daemon=True)
    grpc_thread.start()

# Mount the FastAPI app at the root, and host the Gradio demo at /ui
app = gr.mount_gradio_app(fastapi_app, demo, path="/ui")

# Note: For Hugging Face Spaces using the Gradio SDK, the variable `app` will be detected
# and launched automatically.
