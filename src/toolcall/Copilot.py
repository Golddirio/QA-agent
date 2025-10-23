import ast
from time import time
from jinja2 import Environment, FileSystemLoader
from openai import OpenAI
import re
import json
import demjson3
import sys
from datetime import datetime, timedelta, timezone
import calendar
from pymongo import MongoClient, ReadPreference, WriteConcern
from dateutil.parser import parse
import logfire
import zoneinfo
import os
from dotenv import load_dotenv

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

# Initialize DB Handler
class DBHandler:
    def __init__(self, mongo_url, database_name, collection_name):
        self.mongo_url = mongo_url
        self.client = MongoClient(mongo_url)
        self.database_name = database_name
        self.collection_name = collection_name
        self.collections = self.client[self.database_name][self.collection_name]
        
    def run_structured_search_query(self, query, projection, is_aggregation, page_size=15, page_num=1, **kwargs):
        logfire.info(
            f"Structured Query(without pagination): {query}",
            _tags=["structured_search"],
        )
        if is_aggregation:
            result = self.collections.aggregate(query)
            result_list = list(result)
            return result_list, None, None
        else: 
            if projection:
                pipeline = query + projection + [{ "$project": { "_id" : 0}}]
            else:
                pipeline = query + [{ "$project": { "_id" : 1}}]
            count_result = self.collections.aggregate(pipeline + [{"$count": "total"}])
            total_count = next(count_result, {"total": 0})["total"]

            result = self.collections.aggregate(pipeline)
            result_list = list(result)
            return result_list, [{"count": total_count}], total_count

    def run_vector_search_query(
        self,
        match_query,
        limit=10,
        numCandidates=10000,
        vector_search_type="scene",
        vector_search_caption=" ",
        metadata_client=None,
        possible_projection=None,
        is_aggregation=False
    ):
        if vector_search_type == "scene":
            index = "ObjectEmbedding.clip"
            path = "ObjectEmbedding.clip"
            query_vector = metadata_client.get_text_embedding(
                "clip", vector_search_caption
            )["embedding"]
        elif vector_search_type == "vehicle":
            index = "ObjectEmbedding.clip"
            path = "ObjectEmbedding.clip"
            query_vector = metadata_client.get_text_embedding(
                "clip", vector_search_caption
            )["embedding"]
        elif vector_search_type == "person":
            index = "ObjectEmbedding.aptm"
            path = "ObjectEmbedding.aptm"
            query_vector = metadata_client.get_text_embedding(
                "aptm", vector_search_caption
            )["embedding"]
        else:
            raise ValueError(f"Unknown vector search type: {vector_search_type}")
        vector_search_pipeline = {
            "$vectorSearch": {
                "index": index,
                "path": path,
                "limit": limit,
                "numCandidates": numCandidates,
                "queryVector": query_vector,
            }
        }
        
        logfire.info(
            f"Vector Search Pipeline: {vector_search_pipeline}", _tags=["vector_search"]
        )

        if match_query and not is_aggregation:
            match_query = self.replace_none(match_query)
            vector_search_pipeline["$vectorSearch"]["filter"] = match_query
            new_pipeline = [vector_search_pipeline]
        elif match_query and is_aggregation:
            new_pipeline = [vector_search_pipeline] + [{"$match": match_query}]
        elif not match_query and not is_aggregation:
            new_pipeline = [vector_search_pipeline]


        if possible_projection:
            projection_pipeline = new_pipeline + possible_projection
        elif not possible_projection and not is_aggregation:
            projection_pipeline = new_pipeline + [{"$project": {"_id": 1}}]
        else:
            projection_pipeline = new_pipeline
        count_result = self.collections.aggregate(
            projection_pipeline + [{"$count": "total"}]
        )
        total_count = next(count_result, {"total": 0})["total"]

        result = self.collections.aggregate(projection_pipeline)
        result_list = list(result)
        return result_list, [{"count": total_count}], total_count
    
    def replace_none(self, query):
        if isinstance(query, dict): 
            for k, v in query.items():
                if v is None:
                    query[k] = ""
                else: 
                    self.replace_none(v)
        if isinstance(query, list):
            for i, item in enumerate(query):
                self.replace_none(item)
        return query

CONNECTION_STRING = os.getenv("MONGODB_URI")
DB_NAME = "Cynapse"
COLLECTION_NAME = "t"

db_handler = DBHandler(CONNECTION_STRING, DB_NAME, COLLECTION_NAME)

# --- Helper Functions ---
def parse_llm_response(content, query_type: str):
    is_aggregation = False        
    try:
        if query_type == "find":
            query = json.dumps(content)
            query, projection = parse_query_and_projection(query)
            query = _convert_mph_to_kmh(query)
            query = demjson3.decode(query)
            final_query = parse_datetime(query)
            print(final_query)                                       
            if projection:
                return final_query, [{ "$match": final_query}], [{ "$project": projection}], is_aggregation
            return final_query, [{ "$match": final_query}], None, is_aggregation
        elif query_type == "aggregate":
            is_aggregation= True
            pipeline = json.dumps(content)
            pipeline = _convert_mph_to_kmh(pipeline)
            pipeline = check_and_fix_brackets(pipeline)
            try:
                query = demjson3.decode(pipeline)
                final_query = parse_datetime(query)
            except Exception as e:
                raise ValueError(f"Failed to parse pipeline using ast.literal_eval: {e}")
            return final_query, final_query, None, is_aggregation
        else:
            raise ValueError(f"{content}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in query: {e}")
    
def check_and_fix_brackets(query: str) -> str:
    """
    Checks for unmatched brackets/braces in a query string and removes extra closing ones.
    Supports (), [], {}.
    """
    stack = []
    pairs = {'(': ')', '[': ']', '{': '}'}
    result = []
    
    for i, char in enumerate(query):
        if char in "([{":
            stack.append((char, len(result)))
            result.append(char)
        elif char in ")]}":
            if stack:
                last, pos = stack[-1]
                if pairs[last] == char:
                    stack.pop()
                    result.append(char)
                else:
                    print(f"Skipping unmatched closing '{char}' at position {i}")
            else:
                print(f"Skipping unmatched closing '{char}' at position {i}")
        else:
            result.append(char)
    
    # Any remaining unmatched opening brackets can be closed automatically
    while stack:
        last, pos = stack.pop()
        result.append(pairs[last])
        print(f"Adding missing closing '{pairs[last]}' for '{last}' at position {pos}")
    
    return ''.join(result)

def parse_query_and_projection(content: str):
    stack = []
    idx = 0
    in_string = False
    escape = False
    for i, char in enumerate(content):
        if char == '"' and not escape:
            in_string = not in_string
        elif char == '\\' and not escape:
            escape = True
            continue
        elif not in_string:
            if char == '{':
                stack.append('}')
            elif char == '[':
                stack.append(']')
            elif char == '(':
                stack.append(')')
            elif char in [']', '}', ')']:
                if not stack or stack[-1] != char:
                    raise ValueError("Brackets are not matching.")
                stack.pop()
        escape = False
        if not stack:
            idx = i + 1  # End of the first JSON object
            break
        
    query = content[:idx].strip()
    projection = content[idx + 1:].strip()
    projection = projection if projection else None
    return query, projection

def _convert_mph_to_kmh(query: str) -> str:
    """
    Parse "parseSpeed(80, mph)" to correct value in km/h
    """
    pattern = r"ParseSpeed\(\s*([\d\.]+)\s*,\s*'([\w/]+)'\)"
    def repl(match):
        num = float(match.group(1))
        unit = match.group(2).lower()
        if unit == "mph":
            num = num * 1.60934
        return str(num)

    return re.sub(pattern, repl, query)
        
def parse_datetime(obj):
    operators = {"$gte", "$lte", "$gt", "$lt", "$eq", "$ne"}

    if isinstance(obj, dict):
        new_obj = {}
        for key, val in obj.items():
            if key == "Timestamp" and isinstance(val, dict):
                new_val = {}
                for op, v in val.items():
                    if op in operators and isinstance(v, str):
                        new_val[op] = parse(v)
                    else:
                        new_val[op] = parse_datetime(v)
                new_obj[key] = new_val
            else:
                new_obj[key] = parse_datetime(val)
        return new_obj
    elif isinstance(obj, list):
        return [parse_datetime(item) for item in obj]
    else:
        return obj


# --- Tool Implementation ---
def execute_query(mongo_query, query_type, normal_chat, vector_type, vector_caption, violation_flag, subject):
    if normal_chat == "Yes":
        return {"message": "This is a normal chat or guardrail query. No database query executed."}
    
    without_prefix, query_mongodb, projection, is_aggregation = parse_llm_response(mongo_query, query_type)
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
    else: 
        results, count, count_number = db_handler.run_structured_search_query(
            query_mongodb, projection, is_aggregation
        )
        print("Successfully run through structured search. ")
    
    return {"results": results, "count": count}
    
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "execute_query",
            "description": "Execute the generated MongoDB query against the database and return the results.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mongo_query": {
                        "type": "object",
                        "description": "The MongoDB filter or aggregation pipeline (object or array). When using vector_search, disallow $regex and $exists in query. Set to {} when using vector-only search (i.e. nothing maps to db_schema)",
                    },
                    "query_type": {
                        "type": "string",
                        "description": "The type of query: either 'find' or 'aggregate'. Always set to 'find' when using vector search.",
                    },
                    "normal_chat": {
                        "type": "string",
                        "description": "Indicates if the query is a normal chat or guardrail.",
                    },
                    "vector_type": {
                        "type": "string",
                        "description": "The type of vector search to perform, if any.",
                    },
                    "vector_caption": {
                        "type": "string",
                        "description": "The caption or description for the vector search, if any.",
                    },
                    "violation_flag": {
                        "type": "string",
                        "description": "Indicates if there is any violation flag associated with the query.",
                    },
                    "subject": {
                        "type": "string",
                        "description": "The subject of the query.",
                    },
                },
                "required": ["mongo_query", "query_type", "normal_chat", "vector_type", "vector_caption",  "violation_flag", "subject"],
            },
        }
    }
]

tool_fns = {
    "execute_query": execute_query,
}

class Agent:
    def __init__(self, host_url, model_name, api_key, template):
        self.host_url = host_url
        self.model_name = model_name
        self.api_key = api_key
        self.llm_client = self.initialize_llm_client()
        self.template = template
        self.messages = []

    def initialize_llm_client(self):
        client = OpenAI(
            api_key=self.api_key,
            base_url=self.host_url,
        )
        return client

    def llm_call(self, messages, **kwargs):
        response = self.llm_client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            tools=TOOLS,
            **kwargs
        )
        
        return response

    def render_prompt(self, template, context):
        return template.render(context)

class AgentSearch(Agent):
    def __init__(
        self, host_url, model_name, api_key, template, db_info, examples
    ):
        super().__init__(host_url, model_name, api_key, template)
        self.db_info = db_info
        self.examples = examples
        self.messages = []

    def init_message(
        self,
        conversation_history,
        time_zone_identifier="Asia/Singapore",
        utc_offset="+08:00",
        limit=10,
        numCandidates=10,
    ):
        self.examples = self.examples.replace("{utc_offset}", utc_offset)
        date_references = self.get_date_references()
        date_time_zone = datetime.now().replace(microsecond=0).isoformat() + utc_offset
        context = {
            "db_info": self.db_info,
            "date_references": date_references,
            "date_time_zone": date_time_zone,
            "time_zone_identifier": time_zone_identifier,
            "utc_offset": utc_offset,
            "examples": self.examples
        }
        search_prompt = self.render_prompt(self.template, context)
        messages = [{"role": "system", "content": search_prompt}]
        messages.extend(conversation_history)
        self.messages = messages
    
    def run(self):
        while True:
            response = self.llm_call(
                self.messages, 
                temperature=0.0, 
                top_p=0.5, 
                seed=42, 
                extra_body={"chat_template_kwargs": {"enable_thinking": False}}, 
                max_tokens=1024
            )
            
            msg = response.choices[0].message
            
            if msg.tool_calls:
                self.messages.append(msg.model_dump(include={"role", "content", "tool_calls"}))
                tool = msg.tool_calls[0]
                fn_name = msg.tool_calls[0].function.name
                args = json.loads(tool.function.arguments)
                print(args)
                result = tool_fns[fn_name](**args)
                
                self.messages.append(
                    {
                        "role": "tool",
                        "name": tool.id,
                        "content": json.dumps(result),
                    }
                )
                
            else:
                return msg.content, args
            
  
    @staticmethod
    def get_date_references():
        def format_date_with_day(date):
            return date.strftime("%Y-%m-%d")

        current_date = datetime.now().replace(microsecond=0)
        current_day = current_date.strftime("%A")
        current_month = current_date.strftime("%B")
        current_year = current_date.strftime("%Y")
        current_date_time = current_date.strftime("%Y-%m-%d %H:%M:%S (%A)")
        start_of_current_month_date = current_date.replace(day=1)
        end_of_current_month_date = current_date.replace(
            day=calendar.monthrange(current_date.year, current_date.month)[1]
        )
        last_month_data = current_date - timedelta(days=30)
        start_of_last_month_date = last_month_data.replace(day=1)
        end_of_last_month_date = last_month_data.replace(
            day=calendar.monthrange(last_month_data.year, last_month_data.month)[1]
        )

        start_of_current_week = current_date - timedelta(days=current_date.weekday())

        start_of_last_week = start_of_current_week - timedelta(days=7)
        end_of_last_week = start_of_last_week + timedelta(days=6)

        last_weekend_start = start_of_last_week + timedelta(days=5)
        last_weekend_end = start_of_last_week + timedelta(days=6)

        # Generate days of current week up to current day
        days_of_week = []
        for i in range(current_date.weekday() + 1):
            day = start_of_current_week + timedelta(days=i)
            day_name = day.strftime("%A")
            days_of_week.append(f"        - {day_name}: {format_date_with_day(day)}")
        current_week_days = "\n".join(days_of_week)

        formatted_prompt = f"""- Current Date and Time: {current_date_time}
- Current Week: {format_date_with_day(start_of_current_week)} to {format_date_with_day(current_date)} (today)
    - Days of this week:
        - This Monday: {format_date_with_day(start_of_current_week)}
        - This Tuesday: {format_date_with_day(start_of_current_week + timedelta(days=1))}
        - This Wednesday: {format_date_with_day(start_of_current_week + timedelta(days=2))}
        - This Thursday: {format_date_with_day(start_of_current_week + timedelta(days=3))}
        - This Friday: {format_date_with_day(start_of_current_week + timedelta(days=4))}
        - This Saturday: {format_date_with_day(start_of_current_week + timedelta(days=5))}
        - This Sunday: {format_date_with_day(start_of_current_week + timedelta(days=6))}
- Last Week: {format_date_with_day(start_of_last_week)} to {format_date_with_day(end_of_last_week)}
    - Days of last week:
        - Last Monday: {format_date_with_day(start_of_last_week)}
        - Last Tuesday: {format_date_with_day(start_of_last_week + timedelta(days=1))}
        - Last Wednesday: {format_date_with_day(start_of_last_week + timedelta(days=2))}
        - Last Thursday: {format_date_with_day(start_of_last_week + timedelta(days=3))}
        - Last Friday: {format_date_with_day(start_of_last_week + timedelta(days=4))}
        - Last Saturday: {format_date_with_day(start_of_last_week + timedelta(days=5))}
        - Last Sunday: {format_date_with_day(start_of_last_week + timedelta(days=6))}
- Last Weekend: {format_date_with_day(last_weekend_start)} to {format_date_with_day(last_weekend_end)}
- Current Month: {format_date_with_day(start_of_current_month_date)} to {format_date_with_day(end_of_current_month_date)}
- Last Month: {format_date_with_day(start_of_last_month_date)} to {format_date_with_day(end_of_last_month_date)}
- Morning time: 07:00 to 12:00
- Evening time: 18:00 to 21:00
- Day time: 07:00 to 19:00
- Night time: 19:00 to 07:00 (next day)
- Working days of the week: Monday - Friday
- All the time: 1970-01-01 to {current_date_time}
"""

        return formatted_prompt
