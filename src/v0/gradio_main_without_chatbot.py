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
from .Copilot import DBHandler, Agent, AgentSearch
# from Copilot import DBHandler, Agent, AgentSearch
import gradio as gr
import io
import contextlib

# Get the absolute path to the sibling directory `prompt_server`
# project_root = os.path.abspath(os.path.join(".."))
current_file_dir = os.path.dirname(os.path.abspath(__file__))

# Go one level up to reach the root project dir (i.e., src/)
project_root = os.path.abspath(os.path.join(current_file_dir, ".."))

prompt_server_path = os.path.join(project_root, "prompt_server")

# Add it to sys.path if not already present
if prompt_server_path not in sys.path:
    sys.path.insert(0, prompt_server_path)

from metadata_service_client import MetadataServiceClient

config_path = "../src/prompt_server/config.yaml"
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

with open(db_info_path, "r") as f:
    db_info = f.read()

tools_path = os.path.join(current_dir, "tools.json")

tool_search = json.load(open(tools_path))["tool_search"]
tool_analysis = json.load(open(tools_path))["tool_analysis"]

examples_path = os.path.join(current_dir,"examples_generator")
examples_file_path = os.path.join(examples_path, "examples_cyroad.json")
examples = json.load(open(examples_file_path))


db_schema_enums = {
    # VideoSourceId
    "VSID_ADMIRALTY_ROAD_CAM_1": 1,
    "VSID_WYOMING_TOWNSQUARE_CAM_1": 2,
    "VSID_AYALON_HIGHWAY_CAM_1": 3,
    "VSID_JALAN_BUKIT_MERAH_CAM_1": 4,
    "VSID_FRIANT_ROAD_CAM_1": 5,
    "VSID_AYER_RAJAH_CAM_1": 6,
    "VSID_TUAS_EXPRESSWAY_CAM_1": 7,
    # LocationId
    "LCID_ADMIRALTY_ROAD": 1,
    "LCID_WYOMING_TOWNSQUARE": 2,
    "LCID_AYALON_HIGHWAY": 3,
    "LCID_JALAN_BUKIT_MERAH": 4,
    "LCID_FRIANT_ROAD": 5,
    "LCID_AYER_RAJAH": 6,
    "LCID_TUAS_EXPRESSWAY": 7,
    # Detection.VehicleType
    "VT_CAR": 0,
    "VT_TRUCK": 1,
    "VT_BUS": 2,
    "VT_VAN": 3,
    "VT_MOTORCYCLE": 4,
    "VT_BICYCLE": 5,
    "VT_TAXI": 6,
    "VT_OTHER": 7,
    "VT_UNKNOWN": 8,
    # Detection.VehicleColor
    "VC_WHITE": 0,
    "VC_BLACK": 1,
    "VC_GRAY": 2,
    "VC_SILVER": 3,
    "VC_BLUE": 4,
    "VC_RED": 5,
    "VC_BROWN": 6,
    "VC_GREEN": 7,
    "VC_YELLOW": 8,
    "VC_ORANGE": 9,
    "VC_BEIGE": 10,
    "VC_GOLD": 11,
    "VC_MAROON": 12,
    "VC_PURPLE": 13,
    "VC_PINK": 14,
    "VC_UNCLASSIFIED": -1,
    # Detection.DetectionType
    "DT_VEHICLE": 0,
    "DT_PERSON": 1,
    "DT_TEXT": 3,
    "DT_VEHICLE_ILLEGAL_PARKING": 4,
    "DT_VEHICLE_OVERSPEEDING": 5,
    "DT_VEHICLE_BEATING_RED_LIGHT": 7,
    "DT_VEHICLE_STOPPED_ON_ROAD": 8,
    "DT_VEHICLE_ILLEGAL_UTURN": 10,
}

db_schema_enums_categorized = {
    "Detection.DetectionType": {
        "Vehicle": 0,
        "Person": 1,
        "Text": 3,
        "Vehicle Illegal Parking": 4,
        "Vehicle Overspeeding": 5,
        "Vehicle Beating Red Light": 7,
        "Vehicle Stopped On Road": 8,
        "Vehicle Illegal Uturn": 10,
    },
    "Detection.VehicleType": {
        "Car": 0,
        "Truck": 1,
        "Bus": 2,
        "Van": 3,
        "Motorcycle": 4,
        "Bicycle": 5,
        "Taxi": 6,
        "Other": 7,
        "Unknown": 8,
    },
    "Detection.VehicleColor": {
        "White": 0,
        "Black": 1,
        "Gray": 2,
        "Silver": 3,
        "Blue": 4,
        "Red": 5,
        "Brown": 6,
        "Green": 7,
        "Yellow": 8,
        "Orange": 9,
        "Beige": 10,
        "Gold": 11,
        "Maroon": 12,
        "Purple": 13,
        "Pink": 14,
        "Unclassified": -1,
    },
    "LocationId": {
        "Admiralty Road": 1,
        "Wyoming Townsquare": 2,
        "Ayalon Highway": 3,
        "Jalan Bukit Merah": 4,
        "Friant Road": 5,
        "Ayer Rajah": 6,
        "Tuas Expressway": 7,
    },
}

db_handler = DBHandler(CONNECTION_STRING, DB_NAME, COLLECTION_NAME)

prompt_env = Environment(loader=FileSystemLoader(searchpath=current_dir))
chat_template = prompt_env.get_template("template_chat.jinja2")
discovery_template = prompt_env.get_template("template_discovery.jinja2")
analysis_template = prompt_env.get_template("template_analysis.jinja2")



host_url = "https://openrouter.internal.cynapse.ai/api/v1"
# host_url = "http://192.168.77.199:8000/v1"
# host_url = "http://192.168.77.228:8000/v1"
model_name = "qwen/qwen3-14b"
# model_name = "openai/gpt-oss-20b"
# model_name = "Qwen/Qwen3-14B-AWQ"
# api_key = "GENMASTERSROXXX"
api_key = "test"
# api_key = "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"

copilot = Agent(host_url, model_name, api_key, template=chat_template)
current_date_time = datetime.now().replace(microsecond=0).isoformat()
system_prompt_chat = copilot.render_prompt(
    chat_template, {"current_date_time": current_date_time}
)
copilot.messages.append({"role": "system", "content": system_prompt_chat})

discovery_agent = AgentSearch(
    host_url,
    model_name,
    api_key,
    template=discovery_template,
    db_info=db_info,
    db_schema_enums=db_schema_enums
)
analysis_agent = AgentSearch(
    host_url,
    model_name,
    api_key,
    template=analysis_template,
    db_info=db_info,
    db_schema_enums=db_schema_enums,
)

# Create a log buffer to capture logs
log_buffer = io.StringIO()

def process_query(user_query, previous_output=""):
    results = ""
    output = ""
    query_mongodb = []
    vector_search_type = None
    vector_search_caption = None
    with logfire.span("Turn"):
        # output = previous_output + "\n\n" if previous_output else ""
        copilot.messages.append({"role": "user", "content": f"{user_query} /no_think"})

        logfire.debug(f"User Input: {user_query}", tags=["copilot_chat"])
        # output += "User Input: " + user_query + "\n\n"
        response = copilot.llm_call(
            messages=copilot.messages,
            temperature=0.0,
            tools=[tool_search, tool_analysis],
            extra_body={"include_reasoning": True},
        )
        # print(response)
        tool_calls = response.choices[0].message.tool_calls

        if tool_calls:
            response.choices[0].message.content = ""
            # output += (
            #     "Copilot Response: " + response.choices[0].message.content + "\n\n"
            # )

            copilot.messages.append(response.choices[0].message)
            tool_name = tool_calls[0].function.name
            arguments = tool_calls[0].function.arguments
            tool_id = tool_calls[0].id
            rephrased_query = json.loads(arguments)["user_query"]
            print(f"rephrased query:{rephrased_query}")
            logfire.debug(f"Tool: {tool_name} | Rephrased Query: {rephrased_query}")
            # output += f"Tool: {tool_name} | Rephrased Query: {rephrased_query}\n\n"

            if tool_name == "search_for_detections":
                response = discovery_agent.llm_call_search(rephrased_query)
                print(f"response:{response}")
                content = response.choices[0].message.content
                print(f"content:{content}")
                # output += f"Discovery LLM Response: {content}\n\n"

                (
                    query_mongodb,
                    vector_search_type,
                    vector_search_caption,
                    detections,
                    group_id,
                    error,
                ) = discovery_agent.parse_llm_response(content)
                print(f"query mongodb: {query_mongodb}")
                # output += f"Discovery LLM Response Parsed: {query_mongodb}\n\n"

                if error:
                    output = f"Error: {error}"
                else:
                    if vector_search_type:
                        results, total_count = db_handler.run_vector_search_query(
                            query_mongodb,
                            limit=10,
                            numCandidates=10000,
                            vector_search_type=vector_search_type,
                            vector_search_caption=vector_search_caption,
                            metadata_client=metadata_client,
                        )
                        logfire.info(
                            f"Vector Search Result: {total_count}",
                            _tags=["vector_search", "db_call"],
                        )
                        # output = f"Vector Search Query:\n{json.dumps(query_mongodb, indent=2)}"
                        # output = f"Vector Search Results:\n{json.dumps(total_count, indent=2)}"
                    else:
                        # print(query_mongodb)
                        results, total_count = db_handler.run_structured_search_query(
                            query_mongodb
                        )
                        logfire.info(
                            f"Structured Search: {total_count}",
                            _tags=["structured_search", "db_call"],
                        )
                    # output += f"Discovery Search Result: {total_count}\n\n"
                    copilot.messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_id,
                            "name": tool_name,
                            "content": json.dumps(total_count),
                        }
                    )
            elif tool_name == "perform_analysis":
                response = analysis_agent.llm_call_search(rephrased_query)
                content = response.choices[0].message.content
                (
                    query_mongodb,
                    vector_search_type,
                    vector_search_caption,
                    detections,
                    group_id,
                    error,
                ) = analysis_agent.parse_llm_response(content, type="analysis")

                # output += f"Analysis LLM Response: {content}\n\n"
                # output += f"Analysis LLM Response Parsed: {content}\n\n"

                if error:
                    output = f"Error: {error}"
                else:
                    results, total_count = db_handler.run_analysis_query(
                        query_mongodb
                    )
                    # output += (
                    #     f"Analysis Results: {json.dumps(total_count, indent=2)}\n\n"
                    # )
                    # if group_id:
                    #     output += f"\n\nUse the following enums to understand the results: \n{str(db_schema_enums_categorized[group_id])}"

                    copilot.messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_id,
                            "name": tool_name,
                            "content": json.dumps(results)
                            + (
                                "\n\n Use the following enums to understand the results: "
                                + str(db_schema_enums_categorized[group_id])
                                if group_id
                                else ""
                            )
                            + "/no_think",
                        }
                    )

            # Get final response after tool execution
            response = copilot.llm_call(
                messages=copilot.messages,
                temperature=0.0,
                tools=[tool_search, tool_analysis],
                extra_body={"include_reasoning": True},
            )
            # output += (
            #     f"Copilot Final Response: {response.choices[0].message.content}\n\n"
            # )
            # output += "==============================================================="

            copilot.messages.append(response.choices[0].message)
        else:
            copilot.messages.append(response.choices[0].message)
            # output += (
            #     "Copilot Response: " + response.choices[0].message.content + "\n\n"
            # )
        # chat_history.append((user_query, response.choices[0].message.content))

        return output, results, query_mongodb, vector_search_type, vector_search_caption
        # return chat_history, output, ""


# # Create the Gradio interface
# with gr.Blocks() as demo:

#     gr.Markdown("# AI Assistant")

#     with gr.Row():
#         # Left column - Database Output
#         with gr.Column(scale=1):
#             gr.Markdown("### Database Output")
#             output = gr.Textbox(label="Results", lines=20, interactive=False)

#         # Middle column - Chat
#         with gr.Column(scale=1):
#             gr.Markdown("### Chat")
#             chatbot = gr.Chatbot(height=400)
#             with gr.Row():
#                 msg = gr.Textbox(
#                     label="Enter your query",
#                     placeholder="Ask me anything...",
#                     lines=2,
#                     scale=4,
#                 )
#                 submit = gr.Button("Submit", scale=1)

#     # Set up event handlers
#     submit.click(
#         process_query, inputs=[msg, chatbot, output], outputs=[chatbot, output, msg]
#     )
#     msg.submit(process_query, inputs=[msg, chatbot, output], outputs=[chatbot, output])


def process_queries_from_json(input_file):
    # Load input queries
    with open(input_file, 'r') as f:
        queries_dict = json.load(f)
    
    results = {}
    
    # Process each category and its queries
    for category, queries in queries_dict.items():
        results[category] = []
        
        for query in queries:
            result_for_each_prompt = {
                "original_query": query,
                "final_content": None,
                "query_mongodb": None,
                "vector type": None,
                "vector caption": None,
                "results" : None
                # "count": None
            }
            try:
                # result, final_content, query_mongob, total_count, vector_type, vector_caption = process_query(query)
                output, result, query_mongodb, vector_type, vector_caption = process_query(query)
                result_for_each_prompt["final_content"] = ""
                result_for_each_prompt["query_mongodb"] = query_mongodb
                result_for_each_prompt["results"] = result
                # result_for_each_prompt["count"] = total_count
                result_for_each_prompt["vector type"] = vector_type
                result_for_each_prompt["vector caption"] = vector_caption
            except Exception as e:
                result_for_each_prompt["final_content"] = str(e)
                
            results[category].append(result_for_each_prompt)
    return results

# # Launch the Gradio app
# if __name__ == "__main__":
#     with logfire.span("Copilot Chat"):
#         demo.launch(server_name="127.0.0.1", server_port=7860, share=True)
