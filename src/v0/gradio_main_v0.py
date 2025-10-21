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
model_name = "qwen/qwen3-14b"
api_key = "GENMASTERSROXXX"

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
    with logfire.span("Turn"):
        # output = previous_output + "\n\n" if previous_output else ""
        # output = {
        #     "query": user_query,
        #     "response": "",
        #     "details": {
        #         # "users_input": user_query,
        #         # "copilot_response": "",
        #         # "Tool": None,
        #         # "Rephrased_query": "",
        #         # "Discovery_LLM_response": "",
        #         "Discovery_LLM_response_parsed": "",
        #         "DError": None,
        #         # "Vector_search_query": None,
        #         # "Vector_search_counts": None, 
        #         "Discovery_search_results": {
        #             "count": None,
        #             "_id": []
        #         },
        #         # "Analysis_LLM_response": "",
        #         # "Analysis_LLM_response_parsed": "",
        #         "AError": None,
        #         "Analysis_results": {
        #             "count": None,
        #             "_id": []
        #         },
        #         # "Final_answer": "",
        #         # "copilot_response": ""
        #     }
        # }
        copilot.messages.append({"role": "user", "content": f"{user_query} /no_think"})

        logfire.debug(f"User Input: {user_query}", tags=["copilot_chat"])
        response = copilot.llm_call(
            messages=copilot.messages,
            temperature=0.0,
            tools=[tool_search, tool_analysis],
            extra_body={"include_reasoning": True},
        )

        tool_calls = response.choices[0].message.tool_calls

        if tool_calls:
            # output["response"] = response.choices[0].message.content
            # output["details"]["copilot_response"] = response.choices[0].message.content
            # response.choices[0].message.content = ""
            # output += (
            #     "Copilot Response: " + response.choices[0].message.content + "\n\n"
            # )

            copilot.messages.append(response.choices[0].message)
            tool_name = tool_calls[0].function.name
            arguments = tool_calls[0].function.arguments
            tool_id = tool_calls[0].id
            rephrased_query = json.loads(arguments)["user_query"]

            logfire.debug(f"Tool: {tool_name} | Rephrased Query: {rephrased_query}")
            # output += f"Tool: {tool_name} | Rephrased Query: {rephrased_query}\n\n"
            # output["details"]["Tool"] = tool_name
            # output["details"]["Rephrased_query"] = rephrased_query

            if tool_name == "search_for_detections":
                response = discovery_agent.llm_call_search(rephrased_query)
                content = response.choices[0].message.content

                # output += f"Discovery LLM Response: {content}\n\n"

                # output["details"]["Discovery_LLM_response"] = content

                (
                    query_mongodb,
                    vector_search_type,
                    vector_search_caption,
                    detections,
                    group_id,
                    error,
                ) = discovery_agent.parse_llm_response(content)
                final_query_mongodb = query_mongodb
                # output += f"Discovery LLM Response Parsed: {query_mongodb}\n\n"
                # output["details"]["Discovery_LLM_response_parsed"] = query_mongodb
                # output["details"].append(json.dumps(query_mongodb, indent=2))

                if error:
                    # output = f"Error: {error}"
                    # output["details"]["DError"] = error
                    DError = error
                else:
                    if vector_search_type:
                        results, total_count = db_handler.run_vector_search_query(
                            query_mongodb,
                            limit=500,
                            numCandidates=10000,
                            vector_search_type=vector_search_type,
                            vector_search_caption=vector_search_caption,
                            metadata_client=metadata_client,
                        )
                        logfire.info(
                            f"Vector Search Result: {total_count}",
                            _tags=["vector_search", "db_call"],
                        )
                        #output = f"Vector Search Query:\n{json.dumps(query_mongodb, indent=2)}"
                        #output["details"]["Vector_search_query"] = query_mongodb
                        #output = f"Vector Search Results:\n{json.dumps(total_count, indent=2)}"
                        #output["details"]["Vector_search_results"] = total_count
                        
                    else:
                        results, total_count = db_handler.run_structured_search_query(
                            query_mongodb
                        )
                        logfire.info(
                            f"Structured Search: {total_count}",
                            _tags=["structured_search", "db_call"],
                        )
                    # output += f"Discovery Search Result: {total_count}\n\n"
                    # output["details"]["Discovery_search_results"]["count"] = total_count
                    # output["details"]["Discovery_search_results"]["_id"] = results
                    output = results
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
                # output["details"]["Analysis_LLM_response"] = content
                # output["details"]["Analysis_LLM_response_parsed"] = content
                final_query_mongodb = query_mongodb

                if error:
                    # output = f"Error: {error}"
                    # output["details"]["AError"] = error
                    AError = error
                else:
                    result_list, total_count = db_handler.run_analysis_query(
                        query_mongodb
                    )
                    # output += (
                    #     f"Analysis Results: {json.dumps(total_count, indent=2)}\n\n"
                    # )
                    # output["details"]["Analysis_results"]["count"] = total_count
                    # output["details"]["Analysis_results"]["_id"] = result_list
                    output = result_list
                    # if group_id:
                    #     # output += f"\n\nUse the following enums to understand the results: \n{str(db_schema_enums_categorized[group_id])}"
                    #     output["details"].append("Use the following enums to understand the results: ")
                    #     output["details"].append(str(db_schema_enums_categorized[group_id]))
                    copilot.messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_id,
                            "name": tool_name,
                            "content": json.dumps(result_list)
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
            # output["details"]["Final_answer"] = response.choices[0].message.content
            # output += "==============================================================="

            copilot.messages.append(response.choices[0].message)
        else:
            copilot.messages.append(response.choices[0].message)
            # output += (
            #     "Copilot Response: " + response.choices[0].message.content + "\n\n"
            # )
            # output["details"]["copilot_response"] = response.choices[0].message.content
        

        return final_query_mongodb, output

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
                "final_query_mongodb": None,
                "results" : None
            }
            try:
                final_query_mongdb, result = process_query(query)
                result_for_each_prompt["final_query_mongodb"] = final_query_mongdb
                result_for_each_prompt["results"] = result
                
            except Exception as e:
                result_for_each_prompt = {
                    "original_query": query,
                    "final_query_mongodb": str(e),
                    "results" : str(e)
                }
            results[category].append(result_for_each_prompt)
    return results

# Launch the Gradio app
# if __name__ == "__main__":
#     with logfire.span("Copilot Chat"):
#         prompt_file = Path("../../data/generated_prompts/prompts_20250716_153004.json") 
#         output_file = Path("../../data/generated_prompts/model_responses.json")
#         process_queries_from_json(prompt_file)

 
