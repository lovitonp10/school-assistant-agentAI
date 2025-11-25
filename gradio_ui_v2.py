import gradio as gr
import requests # To call FastAPI backend
import uuid
import os
import logging
from typing import Optional, List, Dict, Any, Tuple
from langchain_community.utilities.wolfram_alpha import WolframAlphaAPIWrapper
from langchain_community.agent_toolkits.load_tools import load_tools

tools = load_tools(["wolfram-alpha"])

# Configure logging for Gradio UI
logging.basicConfig(level=logging.INFO)
gradio_logger = logging.getLogger(__name__) # Use a specific logger for Gradio

# FastAPI backend URL - ensure this matches where your FastAPI app is running
FASTAPI_BACKEND_URL = os.getenv("FASTAPI_BACKEND_URL", "http://127.0.0.1:8000")
# Wolfram Alpha App ID 
WOLFRAM_ALPHA_APPID = os.getenv("WOLFRAM_ALPHA_APPID", "VKQURR-8KTTA3KEKQ")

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



async def handle_submission(
    session_id: str,
    enonce_texte: str,
    enonce_photo_path: Optional[str],
    essai_texte_message: str,
    essai_photo_path: Optional[str]
    # chat_history n'est pas directement envoyé au backend ici,
    # car on suppose que le backend gère l'historique via session_id.
    # Il est géré côté Gradio pour l'affichage.
) -> Tuple[str, str]: # Retourne (assistant_reply, new_session_id)
    """
    Prépare les données et appelle le backend FastAPI.
    Retourne la réponse de l'assistant et le nouvel ID de session (peut être le même).
    """
    gradio_logger.info(f"--- Soumission pour session ID: {session_id} ---")
    gradio_logger.info(f"  Énoncé Texte: '{enonce_texte}'")
    gradio_logger.info(f"  Énoncé Photo Path: {enonce_photo_path}")
    gradio_logger.info(f"  Essai Texte: '{essai_texte_message}'")
    gradio_logger.info(f"  Essai Photo Path: {essai_photo_path}")

    # """"" DEBUT Entrées pour FastAPI """""
    # Ces données seront envoyées à votre backend FastAPI.
    # Assurez-vous que votre backend attend ces champs.
    payload_to_fastapi: Dict[str, Any] = {
        "session_id": session_id,
        "statement_input": enonce_texte if enonce_texte else "",
        "text_input": essai_texte_message if essai_texte_message else "",
        # Vous pourriez ajouter d'autres métadonnées ici si nécessaire
    }

    files_to_fastapi: Dict[str, Tuple[str, Any, str]] = {}
    opened_files_handles: list = [] # Pour garder une trace des fichiers ouverts

    # Préparation de l'image de l'énoncé pour FastAPI
    """if enonce_photo_path and os.path.exists(enonce_photo_path):
        filename_enonce = os.path.basename(enonce_photo_path)
        f_enonce = open(enonce_photo_path, 'rb')
        opened_files_handles.append(f_enonce)
        files_to_fastapi['enonce_photo'] = (filename_enonce, f_enonce, 'image/jpeg') # Adaptez MIME
        gradio_logger.info(f"  Préparation de 'enonce_photo' pour FastAPI: {filename_enonce}")
    elif enonce_photo_path:
        gradio_logger.warning(f"  Chemin enonce_photo fourni mais fichier non trouvé: {enonce_photo_path}")

    # Préparation de l'image de l'essai pour FastAPI
    if essai_photo_path and os.path.exists(essai_photo_path):
        filename_essai = os.path.basename(essai_photo_path)
        f_essai = open(essai_photo_path, 'rb')
        opened_files_handles.append(f_essai)
        files_to_fastapi['essai_photo'] = (filename_essai, f_essai, 'image/jpeg') # Adaptez MIME
        gradio_logger.info(f"  Préparation de 'essai_photo' pour FastAPI: {filename_essai}")
    elif essai_photo_path:
        gradio_logger.warning(f"  Chemin essai_photo fourni mais fichier non trouvé: {essai_photo_path}")"""
    # """"" FIN Entrées pour FastAPI """""


    # Nom du point d'API (adaptez si votre backend utilise un nom différent)
    # Ce endpoint doit accepter les champs définis dans payload_to_fastapi et files_to_fastapi.
    api_endpoint = f"{FASTAPI_BACKEND_URL}/process_exercise/" # Nom de endpoint suggéré

    assistant_reply = "Désolé, une erreur s'est produite lors du traitement."
    current_session_id = session_id # Par défaut, l'ID de session ne change pas

    try:
        if files_to_fastapi:
            response = requests.post(api_endpoint, data=payload_to_fastapi, files=files_to_fastapi)
        else:
            response = requests.post(api_endpoint, data=payload_to_fastapi)

        response.raise_for_status()
        response_data = response.json()

        assistant_reply = response_data.get("reply", "Réponse invalide de l'assistant.")
        current_session_id = response_data.get("session_id", session_id) # Le backend peut retourner un nouvel ID
        gradio_logger.info(f"  Réponse reçue pour session {current_session_id}: {assistant_reply}")

    except requests.exceptions.HTTPError as e:
        gradio_logger.error(f"HTTPError session {session_id}: {e.response.status_code} - {e.response.text}")
        assistant_reply = f"Erreur du serveur ({e.response.status_code}): {e.response.text or 'Aucun détail'}"
    except requests.exceptions.RequestException as e:
        gradio_logger.error(f"RequestException session {session_id}: {e}")
        assistant_reply = f"Erreur de connexion à l'assistant: ({e})"
    except FileNotFoundError as e:
        gradio_logger.error(f"FileNotFoundError session {session_id}: {e}")
        assistant_reply = f"Erreur: Fichier image non trouvé. ({e})"
    except Exception as e:
        gradio_logger.error(f"Erreur inattendue session {session_id}: {e}", exc_info=True)
        assistant_reply = f"Une erreur inattendue s'est produite: {e}"
    finally:
        for f_handle in opened_files_handles:
            try:
                f_handle.close()
            except Exception as e_close:
                gradio_logger.error(f"Erreur en fermant le fichier pour session {session_id}: {e_close}")

    return assistant_reply, current_session_id





def create_header_section() -> None:
    "Create a header section for the Gradio UI."
    gr.Markdown(
        """
        # 📚 Home School Assistant 🧑‍🏫
        Submit firstly your exercise (text and/or image), then you can use the chat for your tries. I'll guide you to the solution with hints and Socratic questions. I won't give you the direct answer!
        """
    )


def create_statement_section() -> Tuple[gr.Textbox, gr.Image]:
    "Create and return UI components for the statement section."
    with gr.Accordion("📝 Statement Section (to be filled in first)", open=True):
        gr.Markdown(
            """
            Please provide the statement text and an optional image.
            """
        )
        with gr.Row():
            enonce_input = gr.Textbox(label="Statement of the exercice", lines=4, placeholder="Describe the exercice here...", scale=3)
            image_input = gr.Image(type="filepath", label="Upload Exercise Image (Optional)", sources=["upload", "clipboard"], scale=1)
    return enonce_input, image_input


def create_tries_chat_section() -> Tuple[gr.Chatbot, gr.Textbox, gr.Image, gr.Button]:
    "Create and return the chat section for user tries."
    gr.Markdown("---")
    gr.Markdown("## ✍️ Chat Section (for your tries)")
    gr.Markdown("Once you have provided the statement above, enter your essay (text and/or image) and click 'Submit Essay'.")

    chatbot_component = gr.Chatbot(label="Chat with the Assistant", height=300, avatar_images=(None, "https://img.icons8.com/fluency/96/teacher.png"), type='messages')
    with gr.Row():
        essay_input = gr.Textbox(scale=3, label="Your Essay", placeholder="Type your essay here...", lines=4)
        image_input = gr.Image(type="filepath", label="Upload Image (Optional)", sources=["upload", "clipboard"], scale=1)
        submit_button = gr.Button("Submit Essay", variant="primary", scale=1)
    return chatbot_component, essay_input, image_input, submit_button




async def chat_logic_wrapper(
    # Valeurs des composants UI
    current_session_id: str,
    current_enonce_texte: str,
    current_enonce_photo_path: Optional[str],
    current_essai_texte: str,
    current_essai_photo_path: Optional[str],
    chat_history: Optional[str]
) -> Tuple[List[List[Optional[str]]], str, Optional[str], str]: # chatbot_hist, essai_txt_out, essai_img_out, new_session_id_out
    """
    Gère la logique d'interaction du chat, appelle le backend et met à jour l'UI.
    """

    # Validation minimale côté client
    if not current_enonce_texte and not current_enonce_photo_path and \
       not current_essai_texte and not current_essai_photo_path:
        chat_history.append([None, "Veuillez fournir un énoncé ou un essai."])
        return chat_history, "", None, current_session_id

    if not current_essai_texte and not current_essai_photo_path:
        # Si l'énoncé est présent mais l'essai est vide, on pourrait ne rien envoyer ou le signaler.
        # Pour l'instant, on laisse le backend décider. Si vous voulez un message immédiat :
        # chat_history.append([current_essai_texte, "Veuillez entrer un texte ou une image pour votre essai."])
        # return chat_history, current_essai_texte, current_essai_photo_path, current_session_id
        pass


    assistant_reply, new_session_id = await handle_submission(
        session_id=current_session_id,
        enonce_texte=current_enonce_texte,
        enonce_photo_path=current_enonce_photo_path,
        essai_texte_message=current_essai_texte,
        essai_photo_path=current_essai_photo_path
    )
    chat_history.append({"role": "user", "content": current_essai_texte or " "})
    chat_history.append({"role": "assistant", "content": assistant_reply})
    #chat_history.append([current_essai_texte or " ", assistant_reply]) # or " " pour éviter None si seule image
    return chat_history, "", None, new_session_id # Efface les champs d'essai, met à jour l'historique et session_id


# --- Construction de l'Interface Gradio avec gr.Blocks ---

with gr.Blocks(title="📚 Assistant Pédagogique Modulaire 🧑‍🏫", theme=gr.themes.Soft()) as demo:
    # 1. État de la session (un ID unique par session utilisateur dans le navigateur)
    # `gr.State` est initialisé avec une fonction lambda pour s'assurer que chaque nouvelle
    # session d'interface utilisateur obtient un ID unique.
    session_id_state = gr.State(lambda: str(uuid.uuid4()))
    gradio_logger.info(f"gr.State pour session_id initialisé.") # Log au moment de la définition du Blocks

    # 2. Sections de l'UI
    create_header_section()
    enonce_texte_input, enonce_photo_input = create_statement_section()
    chatbot_comp, essai_txt_in, essai_img_in, submit_btn = create_tries_chat_section()

    # 3. Connexion des événements UI à la logique
    submit_btn.click(
        fn=chat_logic_wrapper,
        inputs=[
            session_id_state,       # État actuel de l'ID de session
            enonce_texte_input,     # Depuis la section "Énoncé"
            enonce_photo_input,     # Depuis la section "Énoncé"
            essai_txt_in,           # Depuis la ligne d'entrée du chat "Essai"
            essai_img_in,           # Depuis la ligne d'entrée du chat "Essai" (image)
            chatbot_comp            # L'historique est l'état actuel du chatbot
        ],
        outputs=[
            chatbot_comp,           # Met à jour l'affichage du chatbot
            essai_txt_in,           # Efface le champ de texte de l'essai
            essai_img_in,           # Efface le champ d'image de l'essai
            session_id_state        # Met à jour l'état de l'ID de session (si le backend le modifie)
        ]
    )

    # Optionnel : Ajouter des exemples pour guider l'utilisateur
    gr.Examples(
        examples=[
            ["Quel est le théorème de Pythagore et comment s'applique-t-il ?", None, "a²+b²=c² dans un triangle rectangle", None],
            ["Explique le cycle de l'eau.", "path_to_example_water_cycle_image.jpg", "L'eau s'évapore, forme des nuages, puis retombe en pluie.", None],
        ],
        inputs=[enonce_texte_input, enonce_photo_input, essai_txt_in, essai_img_in],
        outputs=[chatbot_comp, essai_txt_in, essai_img_in], # Les exemples ne modifient pas session_id_state
        fn=lambda w,x,y,z: ([ [y or " ", "Exemple chargé. Quelle est votre première question ou essai ?"] ], "", None ), # Simule un premier message après chargement d'exemple
        label="Exemples (remplira les champs d'énoncé et le premier essai)"
    )



if __name__ == "__main__":
    gradio_logger.info(f"Starting Gradio UI, attempting to connect to backend at {FASTAPI_BACKEND_URL}")
    demo.launch()