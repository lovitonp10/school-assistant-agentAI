# fastapi_app.py
from langchain_core.messages import SystemMessage
from typing import Optional, List
import logging # For logging
import os
from langchain_mistralai.chat_models import ChatMistralAI
from langchain_core.prompts import ChatPromptTemplate
from langchain.memory import ConversationBufferWindowMemory
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder, HumanMessagePromptTemplate
from langchain.chains import LLMChain


os.environ["MISTRAL_API_KEY"] = "FVc8yXG57mY7brJpvj12iloPOVcp8S11"


# Configure logging
logging.basicConfig(level=logging.INFO)
# Get a logger instance for this module
logger = logging.getLogger(__name__)