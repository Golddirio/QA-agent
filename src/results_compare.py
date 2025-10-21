from datetime import datetime
import json
from pathlib import Path
from bson import ObjectId
import os
from dotenv import load_dotenv
from db_query import MongoDBQuery
from v1.gradio_main_nonchat import process_queries_from_json
import time



load_dotenv()
CONNECTION_STRING = os.getenv("MONGODB_URI")
DB_NAME = "Cynapse"
COLLECTION_NAME = "t"
OUTPUT_DIR = Path("../data/generated_stats/Chat")

columns = [
    "ColorType",
    "Vehicle",
    "DetType",
    "vehType",
    "LocationID",
    "Speed",
    "Duration",
    "Timestamp",
    "LicensePlate",
    "Logical"
]

color_code_map = {
    "white": 0,
    "black": 1,
    "gray": 2,
    "silver": 3,
    "blue": 4,
    "red": 5,
    "brown": 6,
    "green": 7,
    "yellow": 8,
    "orange": 9,
    "beige": 10,
    "gold": 11,
    "maroon": 12,
    "purple": 13,
    "pink": 14,
    "unclassified": -1
}

vehType_code_map = {
    "Car": 0,
    "Truck": 1,
    "Bus": 2,
    "Van": 3,
    "Motorcycle": 4,
    "Bicycle": 5,
    "Taxi": 6
}

detType_code_map = {
    "Normal": 0,
    "Person": 1,
    "Text": 3,
    "Illegal_Parking": 4,
    "Overspeeding": 5,
    "Beating_Red_Light": 7,
    "Stopped_On_Road": 8,
    "Illegal_Uturn": 10
}

location_code_map = {
    "Admiralty_Road": 1,
    "Wyoming_Townsquare": 2,
    "Ayalon_Highway": 3,
    "Jalan_Bukit_Merah": 4,
    "Friant_Road": 5,
    "Ayer_Rajah": 6,
    "Tuas_Expressway": 7
}

speed_map = {
    "50": 50,
    "60": 60,
    "70": 70,
    "80": 80,
    "90": 90
}

duration_map = {
    "1000": 1000,
    "1100": 1100,
    "1200": 1200
}

timestamp = [
    "2025-07-10",
    "2025-07-11",
    "2025-07-14",
    "2025-07-09",
    "24h",
    "morning",
    "afternoon",
    "evening",
    "night",
    "2 periods",
    "3 periods",
    "daytime",
    "daytime quarter"
]




def evaluate_results_match(g_results: dict, t_results: dict[str, list], items: dict[str, int]):
    stats_for_each = {}
    total_accuracy = 0.0
    num_hundred_accuracy = 0
    num_above_ninety_accuracy = 0

    total_num_prompts = 0

    for name, code in items.items():
        g_ids = set(str(result["_id"]) for result in g_results.get(code, []))
        stats_for_each[name] = []

        for prompt in t_results.get(name, []):
            total_num_prompts += 1
            t_ids = set(
                str(result["_id"])
                for result in prompt.get("results") or []
                if isinstance(result, dict) and "_id" in result
            )
            matches = g_ids & t_ids
            dict_for_each_prompt = {
                "original_feed_prompt": prompt["original_query"],
                "content": prompt["final_content"],
                "query_mongodb": prompt["query_mongodb"],
                "ground_truth_count": int,
                "test_result_count": int,
                "match_count": int,
                "error": int,
                "accuracy": int
            }
            dict_for_each_prompt["ground_truth_count"] = len(g_ids)
            dict_for_each_prompt["test_result_count"] = len(t_ids)
            dict_for_each_prompt["match_count"] = len(matches)
            dict_for_each_prompt["accuracy"] = len(matches) / len(g_ids) if len(g_ids) > 0 else 0.0
            total_accuracy += dict_for_each_prompt["accuracy"]
            if dict_for_each_prompt["accuracy"] == 1.0:
                num_hundred_accuracy += 1
            if dict_for_each_prompt["accuracy"] >= 0.9:
                num_above_ninety_accuracy += 1
            dict_for_each_prompt["error"] = 1 - dict_for_each_prompt["accuracy"]

            stats_for_each[name].append(dict_for_each_prompt)
        
    all_prompt_stats = []
    for name, prompts in stats_for_each.items():
        all_prompt_stats.extend(prompts)

    all_prompt_stats_sorted = sorted(all_prompt_stats, key=lambda x: x["accuracy"])
    lowest_5_prompts = all_prompt_stats_sorted[:5]

    stats_for_each["Overall model"] = {
        "average accuracy": total_accuracy / total_num_prompts,
        "percentage of 100percent accuracy": num_hundred_accuracy / total_num_prompts,
        "percentage of above 90percent accuracy": num_above_ninety_accuracy / total_num_prompts
    }
    return stats_for_each, lowest_5_prompts

def evaluate_results_match_detection_type(g_results: dict, t_results: dict[str, list]):
    stats = {}
    total_ground_truth = 0
    total_test_results = 0
    total_matches = 0


    g_ids = set(str(result["_id"]) for result in g_results.get("vehicles", []))
    stats["vehicles"] = []

    for prompt in t_results.get("vehicles", []):
        t_ids = set(
            str(result["_id"])
            for result in (prompt["results"] or [])
            if isinstance(result, dict) and "_id" in result
        ) 

        matches = g_ids & t_ids
        dict_for_each_prompt = {
            "original_feed_prompt": prompt["original_query"],
            "content": prompt["final_content"],
            "query_mongodb": prompt["query_mongodb"],
            "ground_truth_count": int,
            "test_result_count": int,
            "match_count": int,
            "error": int,
            "accuracy": int
        }
        dict_for_each_prompt["ground_truth_count"] = len(g_ids)
        dict_for_each_prompt["test_result_count"] = len(t_ids)
        dict_for_each_prompt["match_count"] = len(matches)
        dict_for_each_prompt["accuracy"] = len(matches) / len(g_ids) if len(g_ids) > 0 else 0.0
        dict_for_each_prompt["error"] = 1 - dict_for_each_prompt["accuracy"]
        
        stats["vehicles"].append(dict_for_each_prompt)
    return stats

def evaluate_results_match_single_query(g_results: dict, t_results: dict[str, list]):
    stats_for_each = {}
    total_accuracy = 0.0
    num_hundred_accuracy = 0
    num_above_ninety_accuracy = 0

    total_num_prompts = 0

    for key in g_results:
        if key in ("80", "75"):
            g_ids = set(
                result.get("Detection", {}).get("LicensePlate") for result in g_results.get(key, [])
                if result.get("Detection", {}).get("LicensePlate") is not None
            )
        else :
            g_ids = set(str(result["_id"]) for result in g_results.get(key, []))

        stats_for_each[key] = []
        for prompt in t_results.get(key, []):
            total_num_prompts += 1
            t_ids = set(
                str(result["_id"]) if "_id" in result else str(result["Detection"]["LicensePlate"])
                for result in prompt.get("results") or []
                if isinstance(result, dict) and ("_id" in result or ("Detection" in result and "LicensePlate" in result["Detection"]))
            )
            
            matches = g_ids & t_ids
            dict_for_each_prompt = {
                "original_feed_prompt": prompt["original_query"],
                "content": prompt["final_content"],
                # "results": prompt["results"],
                "query_mongodb": prompt["query_mongodb"],
                "ground_truth_count": int,
                "test_result_count": int,
                "match_count": int,
                "error": int,
                "accuracy": int
            }
            dict_for_each_prompt["ground_truth_count"] = len(g_ids)
            dict_for_each_prompt["test_result_count"] = len(t_ids)
            dict_for_each_prompt["match_count"] = len(matches)
            dict_for_each_prompt["accuracy"] = len(matches) / len(g_ids) if len(g_ids) > 0 else 0.0
            total_accuracy += dict_for_each_prompt["accuracy"]
            if dict_for_each_prompt["accuracy"] == 1.0:
                num_hundred_accuracy += 1
            if dict_for_each_prompt["accuracy"] >= 0.9:
                num_above_ninety_accuracy += 1
            dict_for_each_prompt["error"] = 1 - dict_for_each_prompt["accuracy"]

            stats_for_each[key].append(dict_for_each_prompt)
    all_prompt_stats = []
    for key, prompts in stats_for_each.items():
        all_prompt_stats.extend(prompts)

    all_prompt_stats_sorted = sorted(all_prompt_stats, key=lambda x: x["accuracy"])
    lowest_5_prompts = all_prompt_stats_sorted[:5]

    stats_for_each["Overall model"] = {
        "average accuracy": total_accuracy / total_num_prompts,
        "percentage of 100percent accuracy": num_hundred_accuracy / total_num_prompts,
        "percentage of above 90percent accuracy": num_above_ninety_accuracy / total_num_prompts
    }
    return stats_for_each, lowest_5_prompts

def evaluate_results_aggregation(g_results: dict, t_results: dict):
    results = {
        "results for each": list,
        "overall results": dict
    }
    results["results for each"] = []
    count_for_same_set = 0
    num_of_prompts = 0
    results["overall results"] = {
        "percentage of exact correct query": float,
        "non matching queries": list
    }
    results["overall results"]["non matching queries"] = []

    for key in g_results:
        num_of_prompts += 1
        g_results_list = g_results[key]
        if g_results_list is None:
            results[key] = {}
            continue
        for prompt in t_results.get(key, []):
            t_results_list = prompt.get("results")
            if t_results_list:
                for result in t_results_list:
                    if isinstance(result.get('_id'), datetime):
                        result['_id'] = result['_id'].strftime('%Y-%m-%d')
                t_set = set(json.dumps(d, sort_keys=True) for d in t_results_list)
            else :
                t_set = set()
       
        g_set = set(json.dumps(d, sort_keys=True) for d in g_results_list)
        

        only_in_g = g_set - t_set
        only_in_t = t_set - g_set

        dict_for_each_prompt = {
            "original_feed_prompt": prompt["original_query"],
            "content": prompt["final_content"],
            "results": prompt["results"],
            "query_mongodb": prompt["query_mongodb"],
            "only in ground truth results": only_in_g,
            "only in test results": only_in_t
        }
        results["results for each"].append(dict_for_each_prompt)
        if len(only_in_g) == 0 and len(only_in_t) == 0:
            count_for_same_set += 1
        else :
            results["overall results"]["non matching queries"].append(dict_for_each_prompt)

        
        
    results["overall results"]["percentage of exact correct query"] = count_for_same_set / num_of_prompts
    
    return results

def evaluate_results_vector(g_results, t_results):
    results = {}
    num_of_prompts = 0
    count_exact_match = 0

    for key, value in g_results.items():
        results[key] = []
        index = 0
        for k, v in value.items(): #key is the prompt 
            num_of_prompts += 1
            g_set = set(str(res["_id"]) for res in (v or []))
            t_set = set(str(res["_id"]) for res in (t_results.get(key)[index]["results"] or []))
             
            only_in_g = g_set - t_set
            only_in_t = t_set - g_set
            dict_for_each_prompt = {
                "original_feed_prompt": t_results[key][index]["original_query"],
                "content": t_results[key][index]["final_content"],
                "results": t_results[key][index]["results"],
                "query_mongodb": t_results[key][index]["query_mongodb"],
                "only in ground truth results": only_in_g,
                "only in test results": only_in_t
            }
            index += 1
            results[key].append(dict_for_each_prompt)

            if len(only_in_g) == 0 and len(only_in_t) == 0:
                count_exact_match += 1
    results["Overall accuracy"] = {
        "Total number of prompts": int,
        "Accuracy": float    
    }
    results["Overall accuracy"]["Accuracy"] = count_exact_match / num_of_prompts
    results["Overall accuracy"]["Total number of prompts"] = num_of_prompts
    return results

        

if __name__ == "__main__":
    start = time.time()
    # ground_truth_db_query = MongoDBQuery(CONNECTION_STRING, DB_NAME, COLLECTION_NAME)
    
    # for column in columns:
    #     if column == "ColorType":
    #         g_results = ground_truth_db_query.query_all_colors() # {color1: [all returned objects], ...}
    #         prompt_file = Path(f"../data/generated_prompts/{column}/prompt_color_only_fix.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each, lowest_5_prompts= evaluate_results_match(g_results, t_results, color_code_map)
    #     elif column == "Vehicle":
    #         query = {
    #             "Detection.DetectionType": {"$in": [0, 4, 5, 6, 7, 8, 10]}
    #         }
    #         g_results = ground_truth_db_query.query_detection_type(query=query)
    #         prompt_file = Path("../data/generated_prompts/DetType/prompts_20250723_163658.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each = evaluate_results_match_detection_type(g_results, t_results)
    #     elif column == "DetType":
    #         g_results = ground_truth_db_query.query_each_detection_type()
    #         prompt_file = Path("../data/generated_prompts/DetType/prompts_20250730_175153_original.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each, lowest_5_prompts= evaluate_results_match(g_results, t_results, detType_code_map)
    #     elif column == "vehType":
    #         g_results = ground_truth_db_query.query_all_vehTypes()
    #         prompt_file = Path(f"../data/generated_prompts/{column}/prompt_veh.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each, lowest_5_prompts= evaluate_results_match(g_results, t_results, vehType_code_map)
    #     elif column == "LocationID":
    #         g_results = ground_truth_db_query.query_all_locations()
    #         prompt_file = Path(f"../data/generated_prompts/{column}/prompt_location.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each, lowest_5_prompts= evaluate_results_match(g_results, t_results, location_code_map)
        # if column == "Speed":
        #     g_results = ground_truth_db_query.query_all_speed_ranges()
        #     prompt_file = Path(f"../data/generated_prompts/{column}/prompt_speed.json")
        #     t_results = process_queries_from_json(prompt_file)
            # stats_for_each, lowest_5_prompts= evaluate_results_match(g_results, t_results, speed_map)
    #     elif column == "Duration":
    #         g_results = ground_truth_db_query.query_all_duration_ranges()
    #         prompt_file = Path(f"../data/generated_prompts/{column}/prompt_duration.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each, lowest_5_prompts= evaluate_results_match(g_results, t_results, duration_map)
        # elif column == "Timestamp":
        #     g_results = ground_truth_db_query.query_all_timestamps()
        #     prompt_file = Path(f"../data/generated_prompts/{column}/prompt_timestamp.json")
        #     t_results = process_queries_from_json(prompt_file)
            # stats_for_each, lowest_5_prompts= evaluate_results_match_single_query(g_results, t_results)
    #     elif column == "LicensePlate":
    #         g_results = ground_truth_db_query.query_license_plate()
    #         prompt_file = Path(f"../data/generated_prompts/{column}/prompt_licensePlate.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each, lowest_5_prompts= evaluate_results_match_single_query(g_results, t_results)
    #     elif column == "Logical":
    #         g_results = ground_truth_db_query.query_logical()
    #         prompt_file = Path(f"../data/generated_prompts/{column}/prompt_logical_original.json")
    #         t_results = process_queries_from_json(prompt_file)
    #         stats_for_each, lowest_5_prompts= evaluate_results_match_single_query(g_results, t_results)
        # timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        # output_path = os.path.join(OUTPUT_DIR, f"stats_AWQ_newdb_v1_{timestamp}_{column}.json")
        # stats = {}
        # stats["stats_for_each"] = stats_for_each
        # stats["lowest 5 prompts"] = lowest_5_prompts
        # with open(output_path, 'w') as f:
        #     json.dump(t_results, f, indent=2, default=str)
    # For Aggregation Tests
    # g_results = ground_truth_db_query.query_aggregation() 
    prompt_file = Path("../data/generated_prompts/Chat/prompt_chat.json")
    t_results = process_queries_from_json(prompt_file)
    # stats_for_each = evaluate_results_aggregation(g_results, t_results)

    # g_results = ground_truth_db_query.query_vector()
    # prompt_file = Path("../data/generated_prompts/Vector/prompt_vector_copy.json")
    # prompt_file = Path("../data/generated_prompts/Chat/prompt_chat.json")
    # t_results = process_queries_from_json(prompt_file)
    # stats_for_each = evaluate_results_vector(g_results, t_results)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(OUTPUT_DIR, f"stats_finaldb_{timestamp}.json")
    with open(output_path, 'w') as f:
            json.dump(t_results, f, indent=2, default=str)


    
    # ground_truth_db_query.close_connection()
    end = time.time()
    print(f"Execution time: {end - start:.4f} seconds")



            


   
    
    
    

    

    
        
  
         

    # # Connect to MongoDB
    # client = MongoClient(CONNECTION_STRING)
    # collection = client[DB_NAME][COLLECTION_NAME]

    # # Rename fields if they exist
    # rename_filter = {
    #     "$or": [
    #         { "Detection.VehicleType": { "$exists": True } },
    #         { "Detection.VehicleColor": { "$exists": True } },
    #         { "Detection.VehicleEmbedding": { "$exists": True } }
    #     ]
    # }

    # rename_operation = {
    #     "$rename": {
    #         "Detection.VehicleType": "Detection.VType",
    #         "Detection.VehicleColor": "Detection.VColor",
    #         "Detection.VehicleEmbedding": "Detection.VEmbedding"
    #     }
    # }

    # result = collection.update_many(rename_filter, rename_operation)
    # print(f"Matched: {result.matched_count}, Modified: {result.modified_count}")

    # # Verification step: check if any documents still have the old field names
    # remaining_docs = collection.count_documents({
    #     "$or": [
    #         { "Detection.VehicleType": { "$exists": True } },
    #         { "Detection.VehicleColor": { "$exists": True } },
    #         { "Detection.VehicleEmbedding": { "$exists": True } }
    #     ]
    # })

    # if remaining_docs == 0:
    #     print("✅ All specified fields have been renamed successfully.")
    # else:
    #     print(f"⚠️ {remaining_docs} documents still contain old field names.")




    