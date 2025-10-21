from datetime import datetime, timedelta, timezone
import os
import pymongo
from pymongo import MongoClient
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv
import sys


current_file_dir = os.path.dirname(os.path.abspath(__file__))
prompt_server_path = os.path.join(current_file_dir, "prompt_server")
sys.path.insert(0, prompt_server_path)

from metadata_service_client import MetadataServiceClient

config_path = os.path.join(prompt_server_path, "config.yaml")
metadata_client = MetadataServiceClient(config_path=config_path)


speed_range = [
    50,
    60,
    70,
    80,
    90
]

duration_range = [
    1000,
    1100,
    1200
]

date_range = [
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

licensePlate_range = [
    "SKR3808S",
    "SJE6408Z",
    "SKN",
    "SDH" ,
    "80",
    "75"
]

logical_range = [
    "and",
    "and2",
    "and3",
    "and4",
    "and5",
    "and6",
    "and7",
    "and8",
    "and or",
    "not",
    "and or not",
    "and9",
    "and10"
]

aggregation = [
    "violations_per_day_july_2025",
    "avg_speed_per_camera_overspeeding",
    "max_parking_duration_per_lot_ayer_rajah",
    "vehicle_type_count_per_location",
    "red_car_violations_by_location",
    "avg_speed_threshold_per_location_overspeeding",
    "illegal_uturn_count_per_lane_direction",
    "violation_count_by_vehicle_color",
    "avg_illegal_parking_duration_per_day",
    "unique_license_plates_overspeeding_jalan_bukit_merah"
]

vector = {
    "vehicle": [
        "Get black taxi with license plate starting with \"SY\" near school areas.",
        "Retrieve incident reports on bicycle accidents and people gathering.",
        "Find a purple motorcycle in the rain.",
        "Show motorcycles illegally parked at 10 pm on 12th Jan 2025 near traffic lights.",
        "Show me individuals carrying backpacks and wearing sunglasses loitering near the entrance of the park last month.",
        "Find a child riding a bicycle in the park yesterday."
    ],
    "person": [
        # "Show a woman in a red dress crossing the road.",
        # "Get a person carrying two grocery bags.",
        # "Show a child on a bicycle.",
        # "Look for people carrying a kid.",
        # "Find a person wearing a blue raincoat, black pants waiting near a bus stop on 31st October 2024 from  8pm to 9pm."
    ],
    "scene": [
        "Find features with similar color and structure to yellow road markings.",
        "Search for broken glass and vehicle parts on road.",
        "Show scenes of rainy weather.",
        "Get records of crowds near an accident scene.",
        "Search for objects that resemble traffic signs."
    ]
}


class MongoDBQuery:
    def __init__(self, connection_string: str, db_name: str, collection_name: str):
        try:
            self.client = MongoClient(connection_string)
            self.db = self.client[db_name]
            self.collection = self.db[collection_name]
            print("Successfully connected to MongoDB")
        except Exception as e:
            print(f"Error connecting to MongoDB: {e}")
            raise
    def check_indexes(self):
        self.collection.create_index([("Detection.VType", 1)])
        self.collection.create_index([("Detection.VColor", 1)])
        self.collection.create_index([("LocationId", 1)])
        indexes = self.collection.list_indexes()
        for index in indexes:
            print(f"{index}")

    def query_all_colors(self) -> Dict[int, List[Dict[str, Any]]]:
        color_results = {}
        projections = {"_id": 1}

        for color in range(0, 15): 
            try:
                query = {
                    "Detection.DetectionType": {"$in": [0, 4, 5, 6, 7, 8, 10]},
                    "Detection.VColor": color
                    # "Detection.VType": 8
                }
                results = list(self.collection.find(query, projections))
                color_results[color] = results  # results is a list, possibly empty
            except Exception as e:
                print(f"Error querying color {color}: {e}")
                color_results[color] = []
        # query = {
        #     "Detection.VColor": -1
        # }
        # results = list(self.collection.find(query, projections))
        # color_results[-1] = results

        return color_results
    
    def query_detection_type(self, query: Dict) -> Dict[str, List[Dict[str, Any]]]:
        final_results = {
            "vehicles": List
        }
        projections = {"_id": 1}
        try: 
            results = list(self.collection.find(query, projections))
            final_results["vehicles"] = results
        except Exception as e:
            print(f"Error querying DetectionType: {e}")
            final_results["vehicles"] = []
        return final_results
    
    def query_each_detection_type(self) -> Dict[int, List[Dict[str, Any]]]:
        det_results = {}
        projections = {"_id": 1}

        for det in range(0, 2):
            try:
                
                query = {
                    "Detection.DetectionType": det
                }
                if det == 1:
                    query = {
                        "Detection.DetectionType": det,
                        "Timestamp": {
                                    "$gte": datetime(2024, 4, 4, 0, 0, 0, tzinfo=timezone.utc),
                                    "$lte": datetime(2024, 6, 15, 23, 59, 59, tzinfo=timezone.utc),
                                }
                    }
                results = list(self.collection.find(query, projections))
                det_results[det] = results  # results is a list, possibly empty
            except Exception as e:
                print(f"Error querying detection type {det}: {e}")
                det_results[det] = []
        for det in range(3, 6):
            try:
                query = {
                    "Detection.DetectionType": det
                }
                if det == 4:
                    query = {
                        "Detection.DetectionType": det,
                        "Timestamp": {
                                    "$gte": datetime(2025, 2, 5, 10, 0, 0, tzinfo=timezone.utc),
                                    "$lte": datetime(2025, 2, 5, 20, 0, 0, tzinfo=timezone.utc),
                                }
                    }
                if det == 5:
                    query = {
                        "Detection.DetectionType": det,
                        "Timestamp": {
                                    "$gte": datetime(2024, 1, 6, 10, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2024, 11, 25, 0, 0, 0, tzinfo=timezone.utc),
                                }
                    }
                if det == 7:
                    query = {
                        "Detection.DetectionType": det,
                        "Timestamp": {
                                    "$gte": datetime(2024, 3, 15, 14, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2024, 3, 15, 18, 0, 0, tzinfo=timezone.utc),
                                }
                    }
                if det == 8:
                    query = {
                        "Detection.DetectionType": det,
                        "Timestamp": {
                                    "$gte": datetime(2023, 7, 10, 8, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2023, 7, 10, 17, 0, 0, tzinfo=timezone.utc),
                                }
                    }
                results = list(self.collection.find(query, projections))
                det_results[det] = results  # results is a list, possibly empty
            except Exception as e:
                print(f"Error querying detection type {det}: {e}")
                det_results[det] = []
        for det in range(7, 9):
            try:
                query = {
                    "Detection.DetectionType": det
                }
                results = list(self.collection.find(query, projections))
                det_results[det] = results  # results is a list, possibly empty
            except Exception as e:
                print(f"Error querying detection type {det}: {e}")
                det_results[det] = []
        query = {
            "Detection.DetectionType": 10
        }
        det_results[10] = list(self.collection.find(query, projections))
        return det_results
    
    def query_all_vehTypes(self) -> Dict[int, List[Dict[str, Any]]]:
        vehType_results = {}
        projections = {"_id": 1}

        for vehType in range(0, 7): 
            try:
                query = {
                    "Detection.VType": vehType
                }
                results = list(self.collection.find(query, projections))
                vehType_results[vehType] = results  # results is a list, possibly empty
            except Exception as e:
                print(f"Error querying vehicle type {vehType}: {e}")
                vehType_results[vehType] = []

        return vehType_results
    
    def query_all_locations(self) -> Dict[int, List[Dict[str, Any]]]:
        location_results = {}
        projections = {"_id": 1}

        for location in range(1, 8):
            try : 
                query = {
                    "LocationId": location
                }
                results = list(self.collection.find(query, projections))
                location_results[location] = results
            except Exception as e:
                print(f"Error querying location {location}: {e}")
                location_results[location] = []
        return location_results
    
    def query_all_speed_ranges(self) -> Dict[int, List[Dict[str, Any]]]:
        speed_results = {}
        projections = {"_id": 1}

        for speed in speed_range:
            try : 
                query = {
                    "Detection.Speed": {
                        "$gte": speed - 10, 
                        "$lte": speed
                    }
                }
                results = list(self.collection.find(query, projections))
                speed_results[speed] = results
            except Exception as e:
                print(f"Error querying speed range {speed}: {e}")
                speed_results[speed] = []
        return speed_results
    
    def query_all_duration_ranges(self) -> Dict[int, List[Dict[str, Any]]]:
        duration_results = {}
        projections = {"_id": 1}

        for duration in duration_range:
            try :
                query = {
                    "Detection.DetectionType" : 4,
                    "Detection.Duration": {
                        "$gte": duration - 100,
                        "$lte": duration
                    }
                }
                results = list(self.collection.find(query, projections))
                duration_results[duration] = results
            except Exception as e:
                print(f"Error querying duration range {duration}: {e}")
                duration_results[duration] = []
        return duration_results

    def query_all_timestamps(self) -> Dict[str, List[Dict[str, Any]]]:
        timestamp_results = {}
        projections = {"_id": 1}

        for date_str in date_range:
            try :
                if date_str == "2 periods":
                    query = {
                        "$or": [
                            {
                                "Timestamp": {
                                    "$gte": datetime(2025, 7, 10, 0, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2025, 7, 11, 0, 0, 0, tzinfo=timezone.utc),
                                }
                            },
                            {
                                "Timestamp": {
                                    "$gte": datetime(2025, 7, 14, 0, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2025, 7, 15, 0, 0, 0, tzinfo=timezone.utc),
                                }
                            }
                        ]
                    }
                elif date_str == "3 periods":
                    query = {
                        "$or": [
                            {
                                "Timestamp": {
                                    "$gte": datetime(2025, 7, 10, 0, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2025, 7, 11, 0, 0, 0, tzinfo=timezone.utc),
                                }
                            },
                            {
                                "Timestamp": {
                                    "$gte": datetime(2025, 7, 14, 0, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2025, 7, 15, 0, 0, 0, tzinfo=timezone.utc),
                                }
                            },
                            {
                                "Timestamp": {
                                    "$gte": datetime(2025, 7, 21, 0, 0, 0, tzinfo=timezone.utc),
                                    "$lt": datetime(2025, 7, 22, 0, 0, 0, tzinfo=timezone.utc),
                                }
                            }
                        ]
                    }
                elif date_str == "morning":
                    date = datetime.strptime("2025-07-10" + " 06:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                    next_date = date + timedelta(hours=6)
                    query = {"Timestamp": {"$gte": date, "$lt": next_date}}
                elif date_str == "24h":
                    now = datetime.utcnow()
                    start_time = now - timedelta(hours=24)
                    query = {
                        "Timestamp": {
                            "$gte": start_time,
                            "$lt": now
                        }
                    }
                elif date_str == "afternoon":
                    date = datetime.strptime("2025-07-10" + " 12:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                    next_date = date + timedelta(hours=6)
                    query = {"Timestamp": {"$gte": date, "$lt": next_date}}
                elif date_str == "evening":
                    date = datetime.strptime("2025-07-10" + " 18:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                    next_date = date + timedelta(hours=3)
                    query = {"Timestamp": {"$gte": date, "$lt": next_date}}
                elif date_str == "night":
                    date = datetime.strptime("2025-07-10" + " 21:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                    next_date = date + timedelta(hours=9)
                    query = {"Timestamp": {"$gte": date, "$lt": next_date}}
                elif date_str == "daytime":
                    date = datetime.strptime("2025-07-10" + " 06:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                    next_date = date + timedelta(hours=12)
                    query = {"Timestamp": {"$gte": date, "$lt": next_date}}
                elif date_str == "daytime quarter":
                    start_date = datetime(2025, 4, 1)
                    end_date = datetime(2025, 7, 1)
                    query = {
                        "Timestamp": {
                            "$gte": start_date,
                            "$lt": end_date
                        },
                        "$expr": {
                            "$and": [
                                { "$gte": [{ "$hour": "$Timestamp" }, 6] },
                                { "$lt": [{ "$hour": "$Timestamp" }, 18] }
                            ]
                        }
                    }
                else: 
                    date = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    next_date = date + timedelta(days=1)
                    if date_str == "2025-07-09":
                        next_date = date + timedelta(days=7)
                    query = {"Timestamp": {"$gte": date, "$lt": next_date}}
                results = list(self.collection.find(query, projections))
                timestamp_results[date_str] = results
            except Exception as e:
                print(f"Error querying timestamp {date_str}: {e}")
                timestamp_results[date_str] = []
        return timestamp_results
    
    def query_license_plate(self) -> Dict[str, List[Dict[str, Any]]]:
        license_plate_result = {}
        projection_id = {"_id": 1}
        projection_license_plate = {"Detection.LicensePlate": 1, "_id": 0}

        for keyword in licensePlate_range:
            try: 
                if keyword == "SKR3808S":
                    query = {
                        "Detection.DetectionType": 5,
                        "Detection.LicensePlate": keyword
                    }
                    results = list(self.collection.find(query, projection_id))
                    license_plate_result[keyword] = results
                elif keyword == "SJE6408Z":   
                    query = {
                        "Detection.DetectionType": 5,
                        "Detection.LicensePlate": { "$regex": keyword}
                    }
                    results = list(self.collection.find(query, projection_id))        
                    license_plate_result[keyword] = results
                elif keyword == "SKN":   
                    query = {
                        "Detection.DetectionType": 5,
                        "Detection.LicensePlate": { "$regex": keyword}
                    }
                    results = list(self.collection.find(query, projection_id))        
                    license_plate_result[keyword] = results
                elif keyword == "SDH":   
                    query = {
                        "Detection.DetectionType": 5,
                        "Detection.LicensePlate": { "$regex": keyword}
                    }
                    results = list(self.collection.find(query, projection_id))        
                    license_plate_result[keyword] = results
                elif keyword == "80":   
                    query = {
                        "Detection.DetectionType": 5,
                        "Detection.Speed": { "$gt": 80 }
                    }
                    results = list(self.collection.find(query, projection_license_plate))        
                    license_plate_result[keyword] = results
                else:
                    query = {
                        "Detection.DetectionType": 5,
                        "Detection.Speed": { "$gt": 75 }
                    }
                    results = list(self.collection.find(query, projection_license_plate))
                    license_plate_result["75"] = results
            except Exception as e:
                print(f"Error querying license plate {keyword}: {e}")
                license_plate_result[keyword] = []
        return license_plate_result
    
    def query_logical(self) -> Dict[str, List[Dict[str, Any]]]:
        logical_result = {}
        projection_id = {"_id": 1}

        for key in logical_range:
            try : 
                query = {}
                if key == "and":
                    query = {
                        "$and": [ 
                            { "Detection.DetectionType": 5 }, 
                            { "Detection.VColor": 5 }, 
                            { "Detection.VType": 0 },
                            { "Detection.Speed": { "$gt": 50 } } 
                        ] 
                    }
                elif key == "and2":
                    query = {
                        "$and": [
                            { "Detection.LicensePlate": "SYN5079C" },
                            { "Detection.Text": "SINGAPORE" }
                        ]
                    }
                elif key == "and3":
                    query = {
                        "$and": [
                            { "Detection.LicensePlate": "DEG456" },
                            { "Detection.DetectionType": 4 },
                            { "Detection.Speed": { "$gt": 40 } }
                        ]
                    }
                elif key == "and4":
                    query = {
                        "$and": [
                            { "Detection.LicensePlate": "DEG456" },
                            { "Detection.DetectionType": 4 },
                            { "Detection.Speed": { "$gt": 40 } }
                        ]
                    }
                elif key == "and5":
                    query = {
                        "$and": [
                            { "Detection.LicensePlate": "DEG456" },
                            { "Detection.DetectionType": 4 },
                            { "Detection.Speed": { "$gt": 40 } }
                        ]
                    }
                elif key == "and or":
                    query = {
                        "$and": [
                            { "Detection.DetectionType": { "$in": [4, 5, 7, 8, 10] } },
                            { "$or": [ 
                                { "Detection.VColor": 0 }, 
                                { "Detection.VColor": 1 } 
                            ] }
                        ]
                    }
                elif key == "not":
                    query = {
                        "$and": [
                            { "Detection.DetectionType": 4 }, 
                            { "Detection.VType": { "$not": { "$eq": 1 } } }
                        ]
                    }
                else:
                    query = {
                        "$and": [
                            { "LocationId": 3 },
                            { "$or": [
                                { "Detection.DetectionType": 4 },
                                { "Detection.DetectionType": 5 }
                            ]},
                            { "Detection.VColor": { "$not": { "$eq": 2 } } }
                        ]
                    }
                results = list(self.collection.find(query, projection_id))        
                logical_result[key] = results
            except Exception as e:
                print(f"Error querying {key}: {e}")
                logical_result[key] = []
        return logical_result
    
    def query_aggregation(self) -> Dict[str, List[Dict[str, Any]]]:
        result = {}

        for question in aggregation:
            try :
                if question == "violations_per_day_july_2025":
                    pipeline = [
                        {
                            "$match": {
                                "Detection.DetectionType": { "$in": [4, 5, 7, 8, 10] },
                                "Timestamp": {
                                    "$gte": datetime(2025, 7, 1),
                                    "$lt": datetime(2025, 8, 1)
                                }
                            }
                        },
                        {
                            "$group": {
                                "_id": { "$dateToString": { "format": "%Y-%m-%d", "date": "$Timestamp" } },
                                "count": { "$sum": 1 }
                            }
                        },
                        {
                            "$sort": { "_id": 1 }
                        }
                    ]
                elif question == "avg_speed_per_camera_overspeeding":
                    pipeline = [
                        { "$match": { "Detection.DetectionType": 5 } },
                        { "$group": {
                            "_id":  "$VideoSourceId",
                            "avgSpeed": { "$avg": "$Detection.Speed" }
                        }}
                    ]
                elif question == "max_parking_duration_per_lot_ayer_rajah":
                    pipeline = [
                        { "$match": {
                            "LocationId": 6,
                            "Detection.DetectionType": 4
                        }},
                        { "$group": {
                            "_id": "$Detection.LotNumber",
                            "maxDuration": { "$max": "$Detection.Duration" }
                        }}
                    ]
                elif question == "vehicle_type_count_per_location":
                    # pipeline = [
                    #     { "$group": {
                    #         "_id": { "location": "$LocationId", "vtype": "$Detection.VType" },
                    #         "count": { "$sum": 1 }
                    #     }}
                    # ]
                    pipeline = [
                        { "$match": {
                            "Detection.DetectionType": {
                            "$in": [
                                0,
                                4,
                                5,
                                7,
                                8,
                                10
                            ]
                            }
                        }},
                        {
                        "$group": {
                            "_id": {
                                "LocationId": "$LocationId",
                                "VType": "$Detection.VType"
                            },
                            "count": {
                                "$sum": 1
                            }
                        }
                        }
                    ]
                elif question == "red_car_violations_by_location":
                    pipeline = [
                        { "$match": {
                            "Detection.VColor": 5,
                            "Detection.DetectionType": { "$in": [4, 5, 7, 8, 10] }
                        }},
                        { "$group": {
                            "_id": "$LocationId",
                            "count": { "$sum": 1 }
                        }}
                    ]
                elif question == "avg_speed_threshold_per_location_overspeeding":
                    pipeline = [
                        { "$match": { "Detection.DetectionType": 5 } },
                        { "$group": {
                            "_id": "$LocationId",
                            "avgSpeed": { "$avg": "$Detection.Speed" },
                            "avgSpeedThreshold": { "$avg": "$Detection.SpeedThreshold" }
                        }}
                    ]
                elif question == "illegal_uturn_count_per_lane_direction":
                    pipeline = [
                        { "$match": { "Detection.DetectionType": 10 } },
                        { "$group": {
                            "_id": "$Detection.LaneDirection",
                            "count": { "$sum": 1 }
                        }}
                    ]
                elif question == "violation_count_by_vehicle_color":
                    pipeline = [
                        { "$match": { "Detection.DetectionType": { "$in": [4, 5, 7, 8, 10] } } },
                        { "$group": {
                            "_id": "$Detection.VColor",
                            "count": { "$sum": 1 }
                        }}
                    ]
                elif question == "avg_illegal_parking_duration_per_day":
                    pipeline = [
                        { "$match": { "Detection.DetectionType": 4 } },
                        { "$group": {
                            "_id": { "$dateToString": { "format": "%Y-%m-%d", "date": {"$toDate": "$Timestamp"} } },
                            "avgDuration": { "$avg": "$Detection.Duration" }
                        }}
                    ]
                elif question == "unique_license_plates_overspeeding_jalan_bukit_merah":
                    pipeline = [
                        { "$match": {
                            "LocationId": 4,
                            "Detection.DetectionType": 5,
                            "Detection.LicensePlate": { "$ne": None }
                        }},
                        { "$group": { "_id": "$Detection.LicensePlate" } },
                        { "$count": "distinctLicensePlates" }
                    ]

                results = list(self.collection.aggregate(pipeline))
                result[question] = results

            except Exception as e:
                print(f"Error querying {question}: {e}")
                result[question] = []
        return result
    
    def query_vector(self):
        result = {}
        limit = 10
        num_candidates = 10000

        for key, value in vector.items():
            result[key] = {}
            if key == "vehicle":
                index = "VEmbedding"
                path = "Detection.VEmbedding"
                for prompt in value:
                    if prompt == "Search for a blue motorcycle with a broken mirror.":
                        filter = { "$and": [ { "Detection.VType": 4 }, { "Detection.VColor": 4 }]}
                        vector_search_caption = "blue motorcycle with a broken mirror"
                    if prompt == "Show all buses with faded paint.":
                        filter = {"Detection.VType":2}
                        vector_search_caption = "buses with faded paint"
                    if prompt == "Show cars with only one tyre.":
                        filter = {"Detection.VType":0}
                        vector_search_caption = "cars with only one tyre"
                    if prompt == "Show white cars with broken windshields.":
                        filter = {"Detection.VType":0,"Detection.VColor":0}
                        vector_search_caption = "white cars with broken windshields"
                    if prompt == "Show yellow taxis with rooftop luggage.":
                        filter = {"Detection.VType":6,"Detection.VColor":8}
                        vector_search_caption = "yellow taxis with rooftop luggage"
                    if prompt == "Get black taxi with license plate starting with \"SY\" near school areas.":
                        filter = { "$and": [ { "Detection.VType": 4 }, { "Detection.VColor": 4 }]}
                        vector_search_caption = "blue motorcycle with a broken mirror"
                    if prompt ==  "Retrieve incident reports on bicycle accidents and people gathering.":
                        filter = {"Detection.VType":2}
                        vector_search_caption = "buses with faded paint"
                    if prompt == "Find a purple motorcycle in the rain.":
                        filter = {"Detection.VType":0}
                        vector_search_caption = "cars with only one tyre"
                    if prompt == "Show motorcycles illegally parked at 10 pm on 12th Jan 2025 near traffic lights.":
                        filter = {"Detection.VType":0,"Detection.VColor":0}
                        vector_search_caption = "white cars with broken windshields"
                    if prompt == "Show me individuals carrying backpacks and wearing sunglasses loitering near the entrance of the park last month.":
                        filter = {"Detection.VType":0,"Detection.VColor":0}
                        vector_search_caption = "white cars with broken windshields"
                    if prompt == "Find a child riding a bicycle in the park yesterday.":
                        filter = {"Detection.VType":0,"Detection.VColor":0}
                        vector_search_caption = "white cars with broken windshields"
                    if prompt == "Search for objects that resemble traffic signs.":
                        filter = {"Detection.VType":0,"Detection.VColor":0}
                        vector_search_caption = "white cars with broken windshields"
                    query_vector = metadata_client.get_text_embedding(
                        "clip", vector_search_caption
                        )["embedding"]
                    vector_search_pipeline = {
                        "$vectorSearch": {
                            "index": index,
                            "path": path,
                            "limit": limit,
                            "numCandidates": num_candidates,
                            "queryVector": query_vector,
                            "filter": filter
                        }
                    }
                    
                    pipeline = [vector_search_pipeline] + [{"$project": {"_id": 1}}]
                    results_list = list(self.collection.aggregate(pipeline))
                    result[key][prompt] = results_list
            if key == "person":
                index = "PersonEmbedding"
                path = "Detection.PersonEmbedding"
                for prompt in value: 
                    if prompt == "Show a woman in a red dress crossing the road.":
                        filter = {"Detection.DetectionType":1}
                        vector_search_caption = "woman in a red dress crossing the road"
                    if prompt == "Get a person carrying two grocery bags.":
                        filter = {"Detection.DetectionType":1}
                        vector_search_caption = "person carrying two grocery bags"
                    if prompt == "Show a child on a bicycle.":
                        filter = {}
                        vector_search_caption = "child on a bicycle"
                    if prompt == "Look for people carrying a kid.":
                        filter = {"Detection.DetectionType":1}
                        vector_search_caption = "people carrying a kid"
                    if prompt == "Find a person wearing a blue raincoat, black pants waiting near a bus stop on 31st October 2024 from  8pm to 9pm.":
                        filter = {"Detection.DetectionType":1,"Timestamp":{"$gte":datetime(2024, 10, 31, 20, 0, 0, tzinfo=timezone.utc),"$lt":datetime(2024, 10, 31, 21, 0, 0, tzinfo=timezone.utc)}}
                        vector_search_caption = "person wearing blue raincoat black pants waiting near bus stop"
                    query_vector = metadata_client.get_text_embedding(
                            "aptm", vector_search_caption
                        )["embedding"]
                    vector_search_pipeline = {
                        "$vectorSearch": {
                            "index": index,
                            "path": path,
                            "limit": limit,
                            "numCandidates": num_candidates,
                            "queryVector": query_vector,
                            "filter": filter
                        }
                    }
                    pipeline = [vector_search_pipeline] + [{"$project": {"_id": 1}}]
                    results_list = list(self.collection.aggregate(pipeline))
                    result[key][prompt] = results_list
            if key == "scene":
                index = "FrameEmbedding"
                path = "FrameEmbedding"
                filter = {}
                for prompt in value:
                    if prompt == "Find features with similar color and structure to yellow road markings.":
                        vector_search_caption = "yellow road markings"
                    if prompt == "Search for broken glass and vehicle parts on road.":
                        vector_search_caption = "broken glass and vehicle parts on road"
                    if prompt == "Show scenes of rainy weather.":
                        vector_search_caption = "rainy weather"
                    if prompt == "Get records of crowds near an accident scene.":
                        vector_search_caption = "crowds near an accident scene"
                    if prompt == "Search for objects that resemble traffic signs.":
                        vector_search_caption = "objects that resemble traffic signs"
                    query_vector = metadata_client.get_text_embedding(
                            "clip", vector_search_caption
                        )["embedding"]
                    vector_search_pipeline = {
                        "$vectorSearch": {
                            "index": index,
                            "path": path,
                            "limit": limit,
                            "numCandidates": num_candidates,
                            "queryVector": query_vector,
                            "filter": filter
                        }
                    }
                    pipeline = [vector_search_pipeline] + [{"$project": {"_id": 1}}]
                    results_list = list(self.collection.aggregate(pipeline))
                    result[key][prompt] = results_list
           
        return result
    




    def close_connection(self):
        try:
            self.client.close()
            print("MongoDB connection closed")
        except Exception as e:
            print(f"Error closing connection: {e}")
