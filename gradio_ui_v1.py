import gradio as gr
import requests # To call FastAPI backend
import uuid
import os
import logging
from typing import Optional, List, Dict, Any

# Configure logging for Gradio UI
logging.basicConfig(level=logging.INFO)
gradio_logger = logging.getLogger(__name__) # Use a specific logger for Gradio

# FastAPI backend URL - ensure this matches where your FastAPI app is running
FASTAPI_BACKEND_URL = os.getenv("FASTAPI_BACKEND_URL", "http://127.0.0.1:8000")

# This will hold the session ID for the current Gradio user interface instance.
# For a deployed app with multiple users, session management in Gradio needs more care.
# gr.State can be used within Blocks for per-user session state.
# Here, we use a global for simplicity for a single-user local test.
gradio_ui_session_id = str(uuid.uuid4())
gradio_logger.info(f"Gradio UI instance initialized with session ID: {gradio_ui_session_id}")

async def call_fastapi_backend(message: str, history: list[list[str]], image_input_path: Optional[str]) -> str:
    """
    Sends the user's message and optional image to the FastAPI backend
    and returns the assistant's reply.
    'image_input_path' will be a path to a temporary file if an image is uploaded via gr.Image.
    """
    global gradio_ui_session_id # Use the global session ID for this UI instance

    payload = {"text_input": message, "session_id": gradio_ui_session_id}
    files = None
    
    if image_input_path:
        try:
            # Ensure the filename is correctly extracted for the multipart form
            filename = os.path.basename(image_input_path)
            files = {'image_input': (filename, open(image_input_path, 'rb'), 'image/jpeg')} # Assuming jpeg, adjust if needed
            gradio_logger.info(f"Preparing to send image: {filename} for session: {gradio_ui_session_id}")
        except Exception as e:
            gradio_logger.error(f"Error opening image file {image_input_path} for session {gradio_ui_session_id}: {e}")
            return f"Error processing uploaded image: {e}"

    api_endpoint = f"{FASTAPI_BACKEND_URL}/process_exercise/"
    
    assistant_reply = "Sorry, an error occurred." # Default error message
    try:
        if files:
            response = requests.post(api_endpoint, data=payload, files=files)
        else:
            response = requests.post(api_endpoint, data=payload)
        
        response.raise_for_status() 
        response_data = response.json()
        assistant_reply = response_data.get("reply", "Sorry, I didn't get a valid response from the assistant.")
        
        # Update session ID if backend assigned a new one (though current FastAPI logic reuses if provided)
        gradio_ui_session_id = response_data.get("session_id", gradio_ui_session_id)
        gradio_logger.info(f"Received reply for session {gradio_ui_session_id}: {assistant_reply}")

    except requests.exceptions.RequestException as e:
        gradio_logger.error(f"RequestException for session {gradio_ui_session_id} connecting to backend: {e}")
        assistant_reply = f"Error: Could not connect to the assistant. ({e})"
    except Exception as e:
        gradio_logger.error(f"Unexpected error in call_fastapi_backend for session {gradio_ui_session_id}: {e}")
        assistant_reply = f"An unexpected error occurred: {e}"
    finally:
        if files and files['image_input'] and hasattr(files['image_input'][1], 'close'):
            files['image_input'][1].close() # Close the file handle

    return assistant_reply


# Using gr.ChatInterface for a cleaner chat UI
iface = gr.ChatInterface(
    fn=call_fastapi_backend,
    title="📚 Home School Assistant 🧑‍🏫",
    description="Submit your exercise (text and/or image) and I'll guide you to the solution with hints and Socratic questions. I won't give you the direct answer!",
    additional_inputs=[gr.Image(type="filepath", label="Upload Exercise Image (Optional)")],
    #retry_btn="🔄 Retry",
    #undo_btn="↩️ Undo",
    #clear_btn="🗑️ Clear Chat",
    # theme="gradio/soft" # Example theme
)

if __name__ == "__main__":
    gradio_logger.info(f"Starting Gradio UI, attempting to connect to backend at {FASTAPI_BACKEND_URL}")
    iface.launch()