import ast
from time import time
from jinja2 import Environment, FileSystemLoader
from openai import OpenAI
from pydantic import BaseModel
import re
import json
import demjson3
import sys
from datetime import datetime, timedelta, timezone
import calendar
from pymongo import MongoClient, ReadPreference, WriteConcern
from dateutil.parser import parse
import logfire

class VectorSearch(BaseModel):
    type: str = ""
    caption: str = ""

class MongoQueryResponse(BaseModel):
    mongo_query: str
    vector_search: VectorSearch
    response_template: str
    violation_flag: str


json_schema = MongoQueryResponse.model_json_schema()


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
            # extra_body={"guided_json": json_schema},
            **kwargs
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
        conversation_history,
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
            # "date_references": date_references,
            # "time_zone_identifier": time_zone_identifier,
            # "utc_offset": utc_offset,
            # "date_time_zone": date_time_zone,
            # "limit": limit,
            # "numCandidates": numCandidates,
        }
        search_prompt = self.render_prompt(self.template, context)
        messages = [{"role": "system", "content": search_prompt}]
        messages.extend(conversation_history)

        # messages = [
        #     {"role": "system", "content": search_prompt},
        #     {"role": "user", "content": f"User query: {user_query}" + "/no_think"},
        # ]
        
        response = self.llm_call(messages, temperature=0.0, top_p=0.5, seed=42, extra_body={"chat_template_kwargs": {"enable_thinking": False}}, max_tokens=1024)
        # response = self.llm_call(messages, temperature=0.0, top_p=0.5, seed=42)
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
- Day time: 07:00 to 19:00
- Night time: 19:00 to 07:00 (next day)
- Working days of the week: Monday - Friday
- All the time: 1970-01-01 to {current_date_time}
"""

        return formatted_prompt
    
    def parse_overall_responses(self, content):
        data = json.loads(content)
        query_str = data["mongo_query"] 
        # query_str = data["query"] 
        vector_type = ""
        vector_caption = ""
        temp = data.get("vector_search", {})
        if temp and isinstance(temp, dict):
            vector_type = data["vector_search"]["type"]
            vector_caption = data["vector_search"]["caption"]
        response_template = data["response_template"]
        violation_flag = data["violation_flag"]
        return query_str, vector_type, vector_caption, response_template, violation_flag

    
    def parse_llm_response(self, content: str):
        is_aggregation = False
        
        try:
            if content.startswith("db.t.find("):
                match = re.search(r'db\.t\.find\((.*)\)', content, re.DOTALL)
                query, projection = self.parse_query_and_projection(match.group(1))
                
                # print(f"Inside parser: {query}")
                query = self._convert_isodate_to_datetime(query)
                # print(f"{type(query)}")
                raw_query = demjson3.decode(query) if query else {}
                # print(f"Inside parser: {raw_query}")
                projection = json.loads(projection) if projection else {}
                final_query = self._replace_timestamps_with_datetime(raw_query)
                if projection:
                    return final_query, [{ "$match": final_query}], [{ "$project": projection}], is_aggregation
                return final_query, [{ "$match": final_query}], None, is_aggregation
            elif content.startswith("db.t.aggregate("):
                is_aggregation= True
                match = re.search(r'db\.t\.aggregate\((.*)\)', content, re.DOTALL)
                pipeline = match.group(1)
                print(f"{pipeline}")
                pipeline = self.fix_group_id(pipeline)
                pipeline = self.check_and_fix_brackets(pipeline)
                query = self._convert_isodate_to_datetime(pipeline)
                print(f"{query}")
                try:
                    raw_query = demjson3.decode(query) if query else {}
                    final_query = self._replace_timestamps_with_datetime(raw_query)
                    
                except Exception as e:
                    raise ValueError(f"Failed to parse pipeline using ast.literal_eval: {e}")
                return final_query, final_query, None, is_aggregation
            else:
                raise ValueError(f"{content}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in query: {e}")
        
    def fix_group_id(self, query: str) -> str:
        """
        Convert _id in $group stage to quoted field reference with $ if not already done.
        Example:
        _id: LocationId   -> "_id": "$LocationId"
        _id: "$LocationId" -> unchanged
        """
        # Pattern explanation:
        # 1. "_id"\s*:\s*     → match _id key
        # 2. (?!(["$]))       → negative lookahead: skip if starts with " or $
        # 3. (\w+)            → capture the unquoted field name
        pattern = r'("_id"\s*:\s*)(?!(["$]))(\w+)'

        # Replace with "$<fieldname>"
        fixed_query = re.sub(pattern, r'\1"$\3"', query)
        return fixed_query
        
    def check_and_fix_brackets(self, query: str) -> str:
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
                        # Mismatched closing bracket, skip it
                        print(f"Skipping unmatched closing '{char}' at position {i}")
                else:
                    # Extra closing bracket with no opening, skip it
                    print(f"Skipping unmatched closing '{char}' at position {i}")
            else:
                result.append(char)
        
        # Any remaining unmatched opening brackets can be closed automatically
        while stack:
            last, pos = stack.pop()
            result.append(pairs[last])
            print(f"Adding missing closing '{pairs[last]}' for '{last}' at position {pos}")
        
        return ''.join(result)
    
    def parse_query_and_projection(self, content: str):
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
    
    def _convert_isodate_to_datetime(self, query: str) -> str:
        """
        Replaces ISODate("...") in a query string with actual ISO 8601 strings
        so they can be parsed by json.loads and converted later.
        """
        # Find all ISODate occurrences
        pattern = r"ISODate\(['\"]([^'\"]+)['\"]\)"
        # iso_matches = re.findall(r'ISODate\("([^"]+)"\)', query)
        iso_matches = re.findall(pattern, query)
        
        for iso_str in iso_matches:
            # Optional: validate ISO string by parsing first
            try:
                _ = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
            except Exception as e:
                raise ValueError(f"Invalid ISODate format: {iso_str}") from e

            # Replace ISODate(...) with the ISO string in quotes
            # query = query.replace(f'ISODate("{iso_str}")', f'"{iso_str}"')
            query = re.sub(
                rf'ISODate\([\'"]{re.escape(iso_str)}[\'"]\)',
                f'"{iso_str}"',
                query
            )

        return query
    
    def _replace_timestamps_with_datetime(self, obj):
        """
        Recursively replace ISO strings in timestamp fields with datetime objects.
        """
        if isinstance(obj, dict):
            return {
                k: self._replace_timestamps_with_datetime(v)
                for k, v in obj.items()
            }
        elif isinstance(obj, list):
            return [self._replace_timestamps_with_datetime(i) for i in obj]
        elif isinstance(obj, str):
            try:
                # Try to parse ISO 8601 string (only if it looks like a date)
                if re.match(r"\d{4}-\d{2}-\d{2}T", obj):
                    return datetime.fromisoformat(obj.replace("Z", "+00:00")).astimezone(timezone.utc)
            except Exception:
                return obj
        return obj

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
        
    def run_structured_search_query(self, query, projection, is_aggregation, page_size=15, page_num=1, **kwargs):
        logfire.info(
            f"Structured Query(without pagination): {query}",
            _tags=["structured_search"],
        )
        if is_aggregation:
            # print(f"query fed into the aggregation: {query}")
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
            index = "FrameEmbedding"
            path = "FrameEmbedding"
            query_vector = metadata_client.get_text_embedding(
                "clip", vector_search_caption
            )["embedding"]
        elif vector_search_type == "vehicle":
            index = "VEmbedding"
            path = "Detection.VEmbedding"
            query_vector = metadata_client.get_text_embedding(
                "clip", vector_search_caption
            )["embedding"]
        elif vector_search_type == "person":
            index = "PersonEmbedding"
            path = "Detection.PersonEmbedding"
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
            # print(f"after replacement: {match_query}")
            vector_search_pipeline["$vectorSearch"]["filter"] = match_query
            new_pipeline = [vector_search_pipeline]
            # print("Building the pipeline. ")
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
        # print(f"{projection_pipeline}")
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
        
    



    def run_analysis_query(self, query):
        logfire.info(f"Analysis Query: {query}", _tags=["analysis"])
        result = self.collections.aggregate(query)
        result_list = list(result)
        return result_list, [{"count": len(result_list)}]
