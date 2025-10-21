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
DB_NAME = "DynamicSchemaTest"
COLLECTION_NAME = "frames_dynamic_schema_without_trackable"

LOGFIRE_TOKEN = os.getenv("LOGFIRE_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
logfire.configure(token=LOGFIRE_TOKEN)
logfire.instrument_openai()

current_dir = os.path.dirname(os.path.abspath(__file__))
# db_info_path = os.path.join(current_dir, "db_info.txt")
db_info_path = os.path.join(current_dir, "dynamic_db_info_backup.txt")
examples_path = os.path.join(current_dir, "examples.txt")

with open(db_info_path, "r", encoding="utf-8") as f:
    db_info = f.read()

with open(examples_path, "r", encoding="utf-8") as f:
    examples = f.read()

db_schema_map = {
    "Detection.MetadataId": {
        "0": "Normal",
        "1": "Person",
        "3": "Text",
        "4": "Illegal Parking",
        "5": "Overspeeding",
        "7": "Beating Red Light",
        "8": "Stopped On Road",
        "10": "Illegal Uturn"
    },
    "Detection.Attributes.VType": {
        "0": "Car",
        "1": "Truck",
        "2": "Bus",
        "3": "Van",
        "4": "Motorcycle",
        "5": "Bicycle",
        "6": "Taxi",
        "7": "Other",
        "8": "Unknown"
    },
    "Detection.Attributes.VehicleColor": {
        "-1": "Unclassified",
        "0": "White",
        "1": "Black",
        "2": "Gray",
        "3": "Silver",
        "4": "Blue",
        "5": "Red",
        "6": "Brown",
        "7": "Green",
        "8": "Yellow",
        "9": "Orange",
        "10": "Beige",
        "11": "Gold",
        "12": "Maroon",
        "13": "Purple",
        "14": "Pink"
    },
    "LocationId": {
        "1": "Admiralty Road",
        "2": "Wyoming Townsquare",
        "3": "Ayalon Highway",
        "4": "Jalan Bukit Merah",
        "5": "Friant Road",
        "6": "Ayer Rajah",
        "7": "Tuas Expressway"
    },
    "VideoSourceId": {
        "1": "admiralty_road_cam_1",
        "2": "wyoming_townsquare_cam_1",
        "3": "ayalon_highway_cam_1",
        "4": "jalan_bukit_merah_cam_1",
        "5": "friant_road_cam_1",
        "6": "ayer_rajah_cam_1",
        "7": "tuas_expressway_cam_1",
        "9": "wyoming_townsquare_cam_2"
    }
}


db_handler = DBHandler(CONNECTION_STRING, DB_NAME, COLLECTION_NAME)

prompt_env = Environment(loader=FileSystemLoader(searchpath=current_dir))
discovery_template = prompt_env.get_template("context_prompt_dynamic_schema.jinja2")

# host_url_teacher = "https://openai.internal.cynapse.ai/v1"
host_url_teacher = "https://openrouter.internal.cynapse.ai/api/v1"
# host_url = "http://192.168.77.199:8000/v1"
# model_name = "qwen/qwen3-14b"
host_url = "http://192.168.77.228:8000/v1"
# host_url = "https://openrouter.internal.cynapse.ai/api/v1"
model_name_teacher = "openai/gpt-oss-20b"
# model_name_teacher = "gpt-4.1"
model_name = "Qwen/Qwen3-14B-AWQ"
# model_name = "Qwen/Qwen2.5-14B-Instruct-AWQ"
# model_name = "gpt-4.1"
# api_key = "GENMASTERSROXXX"
api_key = "test"

copilot = Agent(host_url_teacher, model_name_teacher, api_key, template=discovery_template)
# Checker agent
teacher = Agent(host_url_teacher, model_name_teacher, api_key, template=discovery_template)
checker = Agent(host_url_teacher, model_name_teacher, api_key, template=prompt_env.get_template("context_prompt_checker.jinja2"))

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
teacher_agent = AgentSearch(
    host_url_teacher,
    model_name_teacher,
    api_key,
    template=discovery_template,
    db_info=db_info,
    examples=examples
)

checker_agent = AgentSearch(
    host_url_teacher,
    model_name_teacher,
    api_key,
    template=prompt_env.get_template("context_prompt_checker.jinja2"),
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
        # conversation_history = []
        logfire.debug(f"User Input: {user_query}", tags=["copilot_chat"])
        conversation_history.append({"role": "user", "content": f"User query: {user_query}"})  
        response, search_prompt= discovery_agent.llm_call_search(False, conversation_history)
        # response_gt, search_prompt_gt = teacher_agent.llm_call_search(conversation_history)
        content = response.choices[0].message.content
        # content_gt = response_gt.choices[0].message.content
        conversation_history.append({"role": "assistant", "content": content})
        print(content)
        # Check the correctness of the content
        # print(f"gt: {content_gt}")
        # checker_response = checker_agent.checker_llm_call_search(user_query, content, content_gt)
        query, query_type, vector_type, vector_caption, response_template, violation_type, subject = discovery_agent.parse_overall_responses(content)
        # checker_content = checker_response.choices[0].message.content
        # checker_flag = checker_agent.checker_parse(checker_content)
        # print(checker_flag)
        # For random query e.g. "Hello"
        if query == "" and query_type == "":
            history = history + [(user_query, response_template)]
            return history, "", response_template, violation_type, vector_type, vector_caption, subject, format_history(), content
        
        print(query)
        without_prefix, query_mongodb, projection, is_aggregation = discovery_agent.parse_llm_response(query, query_type)
        if vector_type and vector_caption:
            results, count, count_number = db_handler.run_vector_search_query(
                match_query=without_prefix, 
                vector_search_type=vector_type, 
                vector_search_caption=vector_caption, 
                metadata_client=metadata_client, 
                possible_projection=projection, 
                is_aggregation=is_aggregation
            )
            print("Successfully run through the vector search. ")
        else : 
            results, count, count_number = db_handler.run_structured_search_query(
                query_mongodb, projection, is_aggregation
            )
            print("Successfully run through structured search. ")
        logfire.info(
            f" Search: {count}",
            _tags=["structured_search", "db_call"],
        )
        
        if results is None:
            response = "No results found."
        else:
            response = substitute_template(results, count_number, response_template, is_aggregation)
        history = history + [(user_query, response)]
        # print(type(results))
        # print(response)
        return history, "", results, violation_type, vector_type, vector_caption, subject, format_history(), content
        # return output, content, query_mongodb, count, vector_type, vector_caption, response

def substitute_template(results, count_number, response_template, is_aggregation):
    responses = []
    if not response_template:
        return "No response template provided."
    
    if not is_aggregation:
        response = response_template.replace("{count}", str(count_number) if count_number is not None else "0")
        return response
    else:
        PLACEHOLDER_PATTERN = re.compile(r"\{([^}]+)\}")
        for doc in results:
            response = response_template
            matches = re.findall(PLACEHOLDER_PATTERN, response_template)
            for match in matches:
                #find all the ids
                if ":" in match:
                    field, field_type = [part.strip() for part in match.split(":", 1)]
                    if field_type == "Detection.MetadataId":
                        query_value = doc.get("_id")
                        if not isinstance(query_value, dict):
                            enum = str(query_value)
                        else:
                            query_value = query_value.get(field_type, "")
                            enum = str(query_value)
                        value = db_schema_map.get(field_type).get(enum, "(Unknown)")
                    elif field_type == "Detection.Attributes.VType":
                        query_value = doc.get("_id")
                        if not isinstance(query_value, dict):
                            enum = str(query_value)
                        else:
                            query_value = query_value.get("DetectionAttributesVType", "")
                            enum = str(query_value)
                        value = db_schema_map.get(field_type).get(enum, f"(Unknown)")
                    elif field_type == "Detection.Attributes.VehicleColor":
                        query_value = doc.get("_id")
                        if not isinstance(query_value, dict):
                            enum = str(query_value)
                        else:
                            query_value = query_value.get("DetectionAttributesVehicleColor", "")
                            enum = str(query_value)
                        value = db_schema_map.get(field_type).get(enum, f"(Unknown)")
                    elif field_type == "LocationId":
                        query_value = doc.get("_id")
                        if not isinstance(query_value, dict):
                            enum = str(query_value)
                        else:
                            query_value = query_value.get(field_type, "")
                            enum = str(query_value)
                        value = db_schema_map.get(field_type).get(enum, f"(Unknown)")
                    elif field_type == "VideoSourceId":
                        query_value = doc.get("_id")
                        if not isinstance(query_value, dict):
                            enum = str(query_value)
                        else:
                            query_value = query_value.get(field_type, "")
                            enum = str(query_value)
                        value = db_schema_map.get(field_type).get(enum, f"(Unknown)")
                    elif field_type == "dateToString":
                        query_value = doc.get("_id")
                        value = query_value.strftime("%Y-%m-%d %H:%M:%S")
                    else:
                        value = doc.get("_id", "")
                        if isinstance(value, float):
                            value = round(value, 2)
                        # elif isinstance(value, datetime):
                        #     value = value.strftime("%Y-%m-%d %H:%M:%S")
                        elif isinstance(value, list):
                            value = ", ".join(map(str, value))
                        else:
                            value = str(value)
                    response = response.replace("{" + match + "}", value)
                else:
                    enum = doc.get(match, "")
                    if isinstance(enum, float):
                        value = round(enum, 2)
                    else:
                        value = enum if enum is not None else 0
                    response = response.replace("{" + match + "}", str(value))
            responses.append(response)       
    
    return "; ".join(responses) if responses else "No results found."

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
        demo.launch(server_name="127.0.0.1", server_port=8000)