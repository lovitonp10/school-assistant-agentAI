# fastapi_app.py
from langchain_core.messages import SystemMessage
from typing import Optional, List
import logging # For logging
import os
from langchain_mistralai.chat_models import ChatMistralAI
from langchain_core.prompts import ChatPromptTemplate
from langchain.memory import ConversationBufferWindowMemory
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder, HumanMessagePromptTemplate, PromptTemplate, SystemMessagePromptTemplate
from langchain.chains import LLMChain


os.environ["MISTRAL_API_KEY"] = "FVc8yXG57mY7brJpvj12iloPOVcp8S11"


# Configure logging
logging.basicConfig(level=logging.INFO)
# Get a logger instance for this module
logger = logging.getLogger(__name__)
print(f"FastAPI App: Logger defined: {logger} for module {__name__}") # Debug print

user_sessions_memory = {}

# --- Socratic Hint Generation Tool ---
# This tool will be called by the agent. It uses an LLM with a very specific prompt to generate hints.

SYSTEM_INSTRUCTIONS = """
You are a Socratic Tutor. Your role is to help a student solve an exercise by providing a single, concise, guiding hint or a probing question.
Say Yes or No in the beginning of each phrase. If it's Yes for this question {exercise_description}, say "Yes, good answer. Congrats !" and conclude.
NEVER give the direct answer or solution if the student doesn't have the good answer. NEVER perform calculations for the student. ONE STEP AT A TIME, DO NOT give away the full solution.
Focus on helping the student identify the NEXT logical step or understand a key concept relevant to their current point of confusion.
If an image is relevant, you can refer to it generally (e.g., "Look at the diagram provided.").
"""

#Image Context (if any): {image_context_summary}

CURRENT_INTERACTION_TEMPLATE = """
Student's Exercise: {exercise_description}
Student's Current Attempt/Question: {student_attempt}


Based on all this, provide one Socratic hint or question to guide the student.
Hint/Question:
"""

# hint_generation_prompt = PromptTemplate.from_template(HINT_PROMPT_TEMPLATE)
hint_generation_prompt = ChatPromptTemplate.from_messages([
    SystemMessagePromptTemplate.from_template(SYSTEM_INSTRUCTIONS),
    MessagesPlaceholder(variable_name="chat_history"),              # 2. Historique de la conversation (sera injecté ici)
    HumanMessagePromptTemplate.from_template(CURRENT_INTERACTION_TEMPLATE)
])


def get_memory_for_session(session_id: str, MAX_HISTORY_LENGTH: int = 20) -> ConversationBufferWindowMemory:
    """
    Function to get the memory for a specific session.
    """
    if session_id not in user_sessions_memory:
        user_sessions_memory[session_id] = ConversationBufferWindowMemory(input_key="student_attempt", memory_key="chat_history", return_messages=True, k=MAX_HISTORY_LENGTH)
    return user_sessions_memory[session_id]


def get_mistral_model(name: str = "mistral-large-latest", temperature: float = 0.7) -> ChatMistralAI:
    """
    Function to get the Mistral model based on the name provided.
    """
    MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY")
    if not MISTRAL_API_KEY:
        raise ValueError("MISTRAL_API_KEY environment variable not set.")


    mistral_llm = ChatMistralAI(
        mistral_api_key=MISTRAL_API_KEY,
        model_name=name,  # Choisis le modèle souhaité
        temperature=temperature  # Ajuste la créativité de la réponse
    )

    return mistral_llm


# Langchain agent interaction
async def get_agent_response_for_session(
    statement_input: Optional[str], 
    statement_photo_input_data_base64: Optional[str] = None,
    text_query: Optional[str] = None, 
    image_base64_data: Optional[str] = None, 
    session_id: str = None, 
    MAX_HISTORY_LENGTH: int = 20
    ) -> str:
    logger.info(f"Agent called for session {session_id} with statement: '{statement_input}' and text: '{text_query}' and image_present: {bool(image_base64_data)}")

    mistral_llm = get_mistral_model(name = "mistral-large-latest", temperature = 0.7)
    hint = await get_mistral_response(session_id, mistral_llm, statement_input, statement_photo_input_data_base64, text_query, image_base64_data, MAX_HISTORY_LENGTH)

    # For now, a simple mock response:
    hint_parts = []
    if text_query:
        hint_parts.append(f"Regarding '{text_query}'")
    if image_base64_data:
        hint_parts.append("(image was processed)")

    if not hint_parts:
         hint_parts.append("I received your input")

    hint_parts.append(hint)
    # hint_parts.append("what's the first principle you should apply here?")
    return ", ".join(hint_parts)


async def get_mistral_response(
    session_id,
    mistral_llm,
    statement_input: str, 
    statement_photo_input_data_base64: Optional[str] = None,
    prompt_text: str = None, 
    image_base64_data: Optional[str] = None,
    MAX_HISTORY_LENGTH: int = 20 
    ) -> str:
    """
    Function to get a response from the Mistral API.
    """
       
    if image_base64_data:
        messages_content = [{"type": "text", "text": prompt_text}]
        messages_content.append(
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64_data}"}} 
        )
    else:
        messages_content = prompt_text

    if statement_photo_input_data_base64:
        statement_content = [{"type": "text", "text": statement_input}]
        statement_content.append(
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{statement_photo_input_data_base64}"}} 
        )
    else:
        statement_content = statement_input

    # 2. Initialiser ConversationBufferMemory
    # - memory_key: Nom sous lequel l'historique sera accessible dans le prompt.
    # - return_messages=True: Crucial pour que la mémoire retourne une liste d'objets Message.
    memory_instance = get_memory_for_session(session_id, MAX_HISTORY_LENGTH) 

    # 3. Créer un ChatPromptTemplate
    # Ce template indique comment formater l'entrée pour le modèle de chat,
    # en séparant l'historique des messages et la nouvelle entrée utilisateur.
    """prompt = hint_generation_prompt.format(
        exercise_description=messages_content,
        student_attempt=statement_content,
        chat_history=memory_instance,
        # image_context_summary=image_context_summary
    )"""


    """prompt = ChatPromptTemplate.from_messages(
        [
            SystemMessage(
                content="You are a chatbot having a conversation with a human."
            ),
            MessagesPlaceholder(
                variable_name="chat_history"
            ), # Endroit où l'historique sera injecté
            HumanMessagePromptTemplate.from_template(
                "{input}"
            ) # Endroit pour la nouvelle entrée utilisateur
        ]
    )"""

    # Le contenu préparé (potentiellement multimodal) va dans la variable "user_input_content"
    chain_input = {"exercise_description": statement_content,
                   "student_attempt": messages_content,}

    # 4. Créer une chaîne (LLMChain ou via LCEL)
    # La chaîne combine le LLM, le prompt et la mémoire.
    chain = LLMChain(
        llm=mistral_llm,
        prompt=hint_generation_prompt,
        memory=memory_instance,
        verbose=True # Mettez à True pour voir les prompts formatés envoyés au LLM
    )

    try:
        mistral_llm_response = await chain.ainvoke(chain_input)
            # Vérifiez la documentation ou l'output de `verbose=True` pour la clé exacte.
        if isinstance(mistral_llm_response, dict) and 'text' in mistral_llm_response:
            return mistral_llm_response['text']
        # Si le llm retourne directement un objet AIMessage (moins courant pour LLMChain par défaut)
        elif hasattr(mistral_llm_response, 'content'):
            return mistral_llm_response.content
        else:
            # Gérer une réponse inattendue
            # logger.warning(f"Format de réponse inattendu: {mistral_response_dict}")
            return str(mistral_llm_response) # Ou une gestion d'erreur plus spécifique
        
    except Exception as e:
        logger.error(f"Error calling Mistral API ({mistral_llm}): {e}")
        return "Sorry, I encountered an error trying to understand that."