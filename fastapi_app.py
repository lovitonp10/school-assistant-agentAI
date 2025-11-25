# fastapi_app.py
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import base64
import uuid
from typing import Optional, Dict
import logging 
from langchain_agent_module import get_agent_response_for_session, get_memory_for_session
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# CORS (Cross-Origin Resource Sharing) middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Restrict in production for security
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store for conversation histories (simple, for personal project)
conversation_histories: Dict = {} # Corrected type hint
MAX_HISTORY_LENGTH = 20 # Limit history length per session

class ExerciseInput(BaseModel): # Not directly used by Form input but good for reference
    text_input: Optional[str] = None
    session_id: Optional[str] = None

class HintResponse(BaseModel): # For response structure
    reply: str
    session_id: str


# @app.post("/process_exercise/", response_model=HintResponse)
@app.post("/process_exercise/")
async def process_exercise(
    #session_id: Optional[str] = Form(None),
    #text_input: Optional[str] = Form(None),
    #image_input: Optional[UploadFile] = File(None) # [14] Gradio can send UploadFile
    session_id: Optional[str] = Form(None),
    statement_input: Optional[str] = Form(None),
    text_input: Optional[str] = Form(None),
    statement_photo_input: Optional[UploadFile] = File(None),
    image_input: Optional[UploadFile] = File(None)
    ):
    if not session_id:
        session_id = str(uuid.uuid4())
        logger.info(f"New session started: {session_id}")
        
    """if session_id not in conversation_histories:
        conversation_histories[session_id] = []
        
    current_history = conversation_histories.get(session_id,)"""

    image_data_base64 = None
    statement_photo_input_data_base64 = None

    user_message_for_history = statement_input if statement_input else ""
    if text_input:
        user_message_for_history += f" (with this essay: {text_input})"

    if image_input:
        if not image_input.content_type or not image_input.content_type.startswith("image/"):
            logger.error(f"Invalid image type for session {session_id}: {image_input.content_type}")
            raise HTTPException(status_code=400, detail="Invalid image file type provided.")

        image_bytes = await image_input.read()
        image_data_base64 = base64.b64encode(image_bytes).decode('utf-8')

        if text_input:
            user_message_for_history += f" (with image: {image_input.filename})"
        else:
            user_message_for_history = f"Image submitted: {image_input.filename}"
        logger.info(f"Image received for session {session_id}: {image_input.filename}, size: {len(image_bytes)} bytes")

    if statement_photo_input:
        if not statement_photo_input.content_type or not statement_photo_input.content_type.startswith("image/"):
            logger.error(f"Invalid image type for session {session_id}: {statement_photo_input.content_type}")
            raise HTTPException(status_code=400, detail="Invalid image file type provided.")

        statement_photo_input_bytes = await statement_photo_input.read()
        statement_photo_input_data_base64 = base64.b64encode(statement_photo_input_bytes).decode('utf-8')

        if statement_input:
            user_message_for_history += f" (with statement image: {statement_photo_input.filename})"
        else:
            user_message_for_history = f"Statement image submitted: {statement_photo_input.filename}"
        logger.info(f"Statement image received for session {session_id}: {statement_photo_input.filename}, size: {len(statement_photo_input_bytes)} bytes")


    if not statement_input and not statement_photo_input:
        logger.warning(f"No statement provided for session {session_id}")
        raise HTTPException(status_code=400, detail="Please provide either text or an image statement for the exercise.")


    if not text_input and not image_input:
        logger.warning(f"No input provided for session {session_id}")
        raise HTTPException(status_code=400, detail="Please provide either text or an image for the exercise.")
    
    # Call the Langchain agent
    try:
        assistant_reply = await get_agent_response_for_session(statement_input, statement_photo_input_data_base64, text_input, image_data_base64, session_id, MAX_HISTORY_LENGTH)
        print(assistant_reply)
    except Exception as e:
        logger.error(f"Error during agent interaction for session {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Error processing your request with the assistant.")

    logger.info(f"Response generated for session {session_id}: '{assistant_reply}'")
    return {"reply": assistant_reply, "session_id": session_id} #, "history": conversation_histories}

# To run this FastAPI app:
# uvicorn fastapi_app:app --reload --port 8000


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)