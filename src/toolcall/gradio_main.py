from pathlib import Path
import sys
import os
from openai import OpenAI
from jinja2 import Environment, FileSystemLoader
import json
import re
from datetime import datetime, timedelta
import calendar
from time import time
import logfire
from dotenv import load_dotenv
import sys
import os
from Copilot import DBHandler, Agent, AgentSearch
import gradio as gr
import io
import time

current_file_dir = os.path.dirname(os.path.abspath(__file__))

project_root = os.path.abspath(os.path.join(current_file_dir, ".."))

prompt_server_path = os.path.join(project_root, "prompt_server")
# Add it to sys.path if not already present
if prompt_server_path not in sys.path:
    sys.path.insert(0, prompt_server_path)

from metadata_service_client import MetadataServiceClient

config_path = "../prompt_server/config.yaml"
metadata_client = MetadataServiceClient(config_path=config_path)

load_dotenv()

CONNECTION_STRING = os.getenv("MONGODB_URI")
DB_NAME = "Cynapse"
COLLECTION_NAME = "t"

LOGFIRE_TOKEN = os.getenv("LOGFIRE_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
logfire.configure(token=LOGFIRE_TOKEN)
logfire.instrument_openai()

current_dir = os.path.dirname(os.path.abspath(__file__))
db_info_path = os.path.join(current_dir, "db_info.txt")
examples_path = os.path.join(current_dir, "examples.txt")

with open(db_info_path, "r") as f:
    db_info = f.read()

with open(examples_path, "r", encoding="utf-8") as f:
    examples = f.read()

db_handler = DBHandler(CONNECTION_STRING, DB_NAME, COLLECTION_NAME)

prompt_env = Environment(loader=FileSystemLoader(searchpath=current_dir))
discovery_template = prompt_env.get_template("context_prompt.jinja2")

host_url = "http://192.168.77.228:8000/v1"
model_name = "Qwen/Qwen3-14B-AWQ"
api_key = "test"

copilot = Agent(host_url, model_name, api_key, template=discovery_template)
current_date_time = datetime.now().replace(microsecond=0).isoformat()
system_prompt_chat = copilot.render_prompt(
    discovery_template, {"current_date_time": current_date_time}
)
copilot.messages.append({"role": "system", "content": system_prompt_chat})

discovery_agent = AgentSearch(
    host_url,
    model_name,
    api_key,
    template=discovery_template,
    db_info=db_info,
    examples=examples
)

# Create a log buffer to capture logs
log_buffer = io.StringIO()
conversation_history = []

def format_history():
    return "\n".join([f"{msg['role'].capitalize()}: {msg['content']}" for msg in conversation_history])

def process_query(user_query, history=None):
    with logfire.span("Turn"):
        logfire.debug(f"User Input: {user_query}", tags=["copilot_chat"])
        
        # Initialize message history
        conversation_history.append({"role": "user", "content": f"User query: {user_query}"})
        discovery_agent.init_message(conversation_history)
        
        # Tool call
        response, args = discovery_agent.run()
        logfire.debug(f"Agent Response: {response}", tags=["copilot_chat"])
        history = history + [(user_query, response)]
        return history, "", response, args.get("violation_flag", ""), args.get("vector_type", ""), args.get("vector_caption", ""), args.get("subject", ""), format_history(), ""
        
def clear_history():
    global conversation_history
    conversation_history = []   
    return [], "", "", "", "", "", "", "", ""

# Create the Gradio interface
with gr.Blocks() as demo:

    gr.Markdown("# AI Assistant")

    with gr.Row():
        # Left column - Database Output
        with gr.Column(scale=1):
            gr.Markdown("### Database Output")
            output = gr.Textbox(label="Results", lines=20, interactive=False)

            gr.Markdown("### Extra Info")
            violation = gr.Textbox(label="Violation Flag", interactive=False)
            vector = gr.Textbox(label="Vector Search Type", lines=5, interactive=False)
            caption = gr.Textbox(label="Vector Search Caption", lines=5, interactive=False)
            subject = gr.Textbox(label="Subject", lines=5, interactive=False)
            history = gr.Textbox(label="Conversation History", lines=5, interactive=False)
            content = gr.Textbox(label="Content by LLM", lines=5, interactive=False)

        # Middle column - Chat
        with gr.Column(scale=1):
            gr.Markdown("### Chat")
            chatbot = gr.Chatbot(height=400)
            with gr.Row():
                msg = gr.Textbox(
                    label="Enter your query",
                    placeholder="Ask me anything...",
                    lines=2,
                    scale=4,
                )
                submit = gr.Button("Submit", scale=1)
                clear = gr.Button("Clear Conversation History", scale=1)

    # Set up event handlers
    submit.click(
        process_query, inputs=[msg, chatbot], outputs=[chatbot, msg, output, violation, vector, caption, subject, history, content]
    )
    msg.submit(process_query, inputs=[msg, chatbot], outputs=[chatbot, msg, output, violation, vector, caption, subject, history, content])
    clear.click(
        clear_history,
        inputs=[],
        outputs=[chatbot, msg, output, violation, vector, caption, subject, history, content],
    )

if __name__ == "__main__":
    with logfire.span("Copilot Chat"):
        demo.launch(server_name="0.0.0.0", server_port=8000)