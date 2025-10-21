from jinja2 import Environment, FileSystemLoader
from openai import OpenAI
import re
import json
import sys
from datetime import datetime, timedelta
import calendar
from pymongo import MongoClient
from dateutil.parser import parse
import logfire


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
            model=self.model_name, messages=messages, **kwargs
        )
        return response

    def render_prompt(self, template, context):
        return template.render(context)

    @staticmethod
    def extract_json_from_text(text):
        """
        Extracts and parses JSON content from text.
        It first looks for JSON within a Markdown-style code block, and if not found,
        it attempts to extract the first JSON-like structure enclosed in curly braces.

        Args:
            text (str): The string output to parse.

        Returns:
            dict: The parsed JSON object as a dictionary, or an empty dictionary if no valid JSON is found.
        """
        try:
            block_match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
            if block_match:
                json_content = block_match.group(1).strip()
                return json.loads(json_content)

            json_match = re.search(r"\{.*\}", text, re.DOTALL)
            if json_match:
                json_part = json_match.group()
                return json.loads(json_part)

        except (json.JSONDecodeError, TypeError):
            print("Error parsing JSON:", sys.exc_info()[1])

        return {}


class AgentSearch(Agent):
    def __init__(
        self, host_url, model_name, api_key, template, db_info, db_schema_enums
    ):
        super().__init__(host_url, model_name, api_key, template)
        self.db_info = db_info
        self.db_schema_enums = db_schema_enums

    def replace_enum_with_value(self, content):
        for enum_key, enum_value in self.db_schema_enums.items():
            enum_key_str = f'"{str(enum_key)}"'
            content_str = str(content)

            if enum_key_str in content_str:
                content = content.replace(enum_key_str, str(enum_value))
        return content

    def llm_call_search(
        self,
        user_query,
        time_zone_identifier="Asia/Kolkata",
        utc_offset="+05:30",
        limit=10,
        numCandidates=10,
    ):
        date_time_zone = datetime.now().replace(microsecond=0).isoformat() + utc_offset
        date_references = self.get_date_references()
        context = {
            "db_info": self.db_info,
            # "examples": self.examples,
            "date_references": date_references,
            "time_zone_identifier": time_zone_identifier,
            "utc_offset": utc_offset,
            "date_time_zone": date_time_zone,
            "limit": limit,
            "numCandidates": numCandidates,
        }
        search_prompt = self.render_prompt(self.template, context)

        messages = [
            {"role": "system", "content": search_prompt},
            {"role": "user", "content": f"User query: {user_query}" + "/no_think"},
        ]

        response = self.llm_call(messages, temperature=0.0)
        # content = self.replace_enum_with_value(response.choices[0].message.content)
        # content_json = self.extract_json_from_text(content)

        return response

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

    def parse_llm_response(self, content, type="search"):
        """
        Parse the LLM response and return the MongoDB query
        """
        (
            query,
            vector_search_type,
            vector_search_caption,
            detections,
            group_id,
            error,
        ) = (
            None,
            None,
            None,
            None,
            None,
            None,
        )
        content = self.replace_enum_with_value(content)
        content_json = self.extract_json_from_text(content)

        if "error" in content_json:
            error = content_json["error"]
        else:
            query = content_json["query"]
            if type == "search":
                vector_search_type = content_json["vector_search"]["type"]
                vector_search_caption = content_json["vector_search"]["caption"]
            if type == "analysis":
                group_id = content_json["group_id"]
            detections = content_json["detections"]

            if not query:
                print("no structured query")
            else:
                query = self.replace_timestamps_for_mongodb(query)
                query = self.replace_parse_speed(query)
        return (
            query,
            vector_search_type,
            vector_search_caption,
            detections,
            group_id,
            error,
        )

    def extract_embed_text(self, query_dict):
        """Extract the text and model type from Embed function in queryVector field

        Args:
            query_dict (dict): Query dictionary containing vectorSearch

        Returns:
            tuple: (model_type, text) extracted from Embed function, or (None, None) if not found
        """
        if not isinstance(query_dict, dict):
            return None, None

        vector_search = query_dict.get("$vectorSearch", {})
        query_vector = vector_search.get("queryVector", "")

        # Extract model type and text between single quotes
        match = re.search(r"Embed\('([^']*)',\s*'([^']*)'", query_vector)
        if match:
            return match.group(1), match.group(2)
        return None, None

    def replace_timestamps_for_mongodb(self, obj):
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
                            new_val[op] = self.replace_timestamps_for_mongodb(v)
                    new_obj[key] = new_val
                else:
                    new_obj[key] = self.replace_timestamps_for_mongodb(val)
            return new_obj
        elif isinstance(obj, list):
            return [self.replace_timestamps_for_mongodb(item) for item in obj]
        else:
            return obj

    def convert_parse_speed(self, value):
        """
        If value matches ParseSpeed(num, 'unit'), convert and return the numeric speed in km/h.
        Otherwise, return value unchanged.
        """
        pattern = r"ParseSpeed\(([\d\.]+),\s*'(\w+/h)'\)"
        match = re.fullmatch(pattern, value)
        if not match:
            return value

        num = float(match.group(1))
        unit = match.group(2).lower()

        if unit == "km/h":
            return num
        elif unit == "mph":
            return num * 1.60934
        else:
            # unknown unit, return as is or raise error if you prefer
            return num

    def replace_parse_speed(self, obj):
        """
        Recursively traverse obj and replace ParseSpeed(...) strings with converted numeric values.
        """
        if isinstance(obj, dict):
            return {k: self.replace_parse_speed(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self.replace_parse_speed(item) for item in obj]
        elif isinstance(obj, str):
            return self.convert_parse_speed(obj)
        else:
            return obj


class DBHandler:
    def __init__(self, mongo_url, database_name, collection_name):
        self.mongo_url = mongo_url
        self.client = MongoClient(mongo_url)
        self.database_name = database_name
        self.collection_name = collection_name
        self.collections = self.client[self.database_name][self.collection_name]

    def run_structured_search_query(self, query, page_size=15, page_num=1, **kwargs):

        # skip = (page_num - 1) * page_size
        # paginated_query = query + [{"$skip": skip}, {"$limit": page_size}]

        logfire.info(
            f"Structured Query(without pagination): {query}",
            _tags=["structured_search"],
        )
        pipeline = query + [{"$project": {"_id": 1}}]

        # Safe total count retrieval
        count_result = self.collections.aggregate(pipeline + [{"$count": "total"}])
        total_count = next(count_result, {"total": 0})["total"]

        result = self.collections.aggregate(pipeline)
        result_list = list(result)
        return result_list, [{"count": total_count}]

    def run_vector_search_query(
        self,
        match_query,
        page_size=15,
        page_num=1,
        limit=10,
        numCandidates=10000,
        vector_search_type="scene",
        vector_search_caption=" ",
        metadata_client=None,
    ):
        filter_query = match_query[0]["$match"] if match_query else None
        if vector_search_type == "scene":
            index = "FrameEmbedding"
            path = "FrameEmbedding"
            query_vector = metadata_client.get_text_embedding(
                "clip", vector_search_caption
            )["embedding"]
        elif vector_search_type == "vehicle":
            index = "VehicleEmbedding"
            path = "Detection.VehicleEmbedding"
            query_vector = metadata_client.get_text_embedding(
                "clip", vector_search_caption
            )["embedding"]
        elif vector_search_type == "person":
            index = "PersonEmbedding"
            path = "Detection.PersonEmbedding"
            query_vector = metadata_client.get_text_embedding(
                "aptm", vector_search_caption
            )["embedding"]
        
        vector_search_pipeline = [
            {
                "$vectorSearch": {
                    "filter": {"$and": [filter_query]} if filter_query else None,
                    "index": index,
                    "path": path,
                    "limit": limit,
                    "numCandidates": numCandidates,
                    "queryVector": query_vector,
                }
            }
        ]
        logfire.info(
            f"Vector Search Pipeline: {vector_search_pipeline}", _tags=["vector_search"]
        )

        # skip = (page_num - 1) * page_size
        # paginated_query = vector_search_pipeline + [
        #     {"$skip": skip},
        #     {"$limit": page_size},
        # ]

        # Safe total count retrieval
        pipeline = vector_search_pipeline + [{"$project": {"_id": 1}}]
        count_result = self.collections.aggregate(
            pipeline + [{"$count": "total"}]
        )
        total_count = next(count_result, {"total": 0})["total"]

        result = self.collections.aggregate(pipeline)
        result_list = list(result)
        return result_list, [{"count": total_count}]

    def run_analysis_query(self, query):
        logfire.info(f"Analysis Query: {query}", _tags=["analysis"])
        query = query + [{"$project": {"_id": 1}}]
        result = self.collections.aggregate(query)
        result_list = list(result)
        return result_list, [{"count": len(result_list)}]
