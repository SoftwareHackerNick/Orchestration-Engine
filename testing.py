import requests
import asyncio
from executor_core import EnhancedWorkflowEngine

def send_workflow_request():
    url = "http://localhost:8080/execute"
    
    payload = {
        "session_id": "test-123",
        "video_type": "YouTube",
        "topic": "create a video on how ai is replacing human intelligence in today's world",
        "duration": "1 min",
        "category": "Educational",
        "speaker": "Narrator",
    }
    
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()  # Raises an error for 4xx/5xx responses
        print("Response:", response.json())  # Print successful response
    except requests.exceptions.RequestException as e:
        print("Error:", e)

# Run the function
send_workflow_request()

# if __name__ == "__main__":
#     async def main():
#         workflow = {
#         "nodes": [
#             {
#                 "id": "gathering-informationr",
#                 "server_script_path": "https://94e9-2401-4900-190c-4d9b-b109-8145-973f-8b0b.ngrok-free.app/sse",
#                 "server_tools": [
#                     {
#                         "tool_id": 1,
#                         "tool_name": "gather-video-info",
#                         "endpoint": "/video",
#                         "input_schema": {
#                             "predefined_fields": [
#                                 {
#                                     "field_name": "session_id",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "Session ID for the request"},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "video_type",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The type of video platform."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "topic",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The topic of the video (max 500 characters)."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "duration",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The duration of the video."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "category",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The category of the video."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "speaker",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The type of speaker in the video."},
#                                     "required": True
#                                 },
#                             ]
#                         },
#                         "output_schema": {
#                             "predefined_fields": [
#                                 {
#                                     "field_name": "collected_data",
#                                     "data_type": {
#                                         "type": "object",
#                                         "description": "Collected data object"
#                                     }
#                                 }
#                             ]
#                         }
#                     }   
#                 ]
                
#             },
#             {
#                 "id": "store-info-database",
#                 "server_script_path": "https://pretty-singers-laugh.loca.lt/sse",
#                 "server_tools": [
#                     {
#                         "tool_id": 2,
#                         "tool_name": "store-video-info",
#                         "endpoint": "/store",
#                         "input_schema": {
#                             "predefined_fields": [
#                                 {
#                                     "field_name": "session_id",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "Session ID for the request"},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "video_type",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The type of video platform."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "topic",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The topic of the video (max 500 characters)."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "duration",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The duration of the video."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "category",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The category of the video."},
#                                     "required": True
#                                 },
#                                 {
#                                     "field_name": "speaker",
#                                     "data_type": {
#                                         "type": "string", 
#                                         "description": "The type of speaker in the video."},
#                                     "required": True
#                                 },
#                             ]
#                         },
#                         "output_schema": {
#                             "predefined_fields": [
#                                 {
#                                     "field_name": "storage_status",
#                                     "data_type": {
#                                         "type": "string",
#                                         "description": "prints the status of the stored data"
#                                     }
#                                 }
#                             ]
#                         }
#                     }
#                 ]
                
#             }
#         ],
#         "transitions": [
#             {
#                 "id": "gather_info_transition",
#                 "sequence": 1,
#                 "transition_type": "initial",
#                 "node_info": {
#                     "node_id": "gathering-informationr",
#                     "tools_to_use": [
#                         {
#                             "tool_id": 1,
#                             "tool_name": "gather-video-info",
#                             "tool_params": {
#                             "items": [
#                                     {
#                                             "field_name": "session_id",
#                                             "data_type": "string",
#                                             "field_value": "test-123"
#                                         },
#                                         {
#                                             "field_name": "video_type",
#                                             "data_type": "string",
#                                             "field_value": "YouTube"
#                                         },
#                                         {
#                                             "field_name": "topic",
#                                             "data_type": "string",
#                                             "field_value": "AI in Healthcare"
#                                         },
#                                         {
#                                             "field_name": "duration",
#                                             "data_type": "string",
#                                             "field_value": "30 minutes"
#                                         },
#                                         {
#                                             "field_name": "category",
#                                             "data_type": "string",
#                                             "field_value": "Educational"
#                                         },
#                                         {
#                                             "field_name": "speaker",
#                                             "data_type": "string",
#                                             "field_value": "Narrator"
#                                         },
#                                 ]
#                             }
#                         }
#                     ],
#                     "input_data": [
#                     {
#                         "from": "Start",
#                         "data_type": "object"
#                     }
#                     ],
#                     "output_data": [
#                         {
#                             "to": "store-info-database",
#                             "data_type": "object"
#                         }
#                     ]

#                 },
#                 "end": False
#             },
#             {
#                 "id": "store_db_transition",
#                 "sequence": 2,
#                 "transition_type": "standard",
#                 "node_info": {
#                         "node_id": "store-info-database",
#                         "tools_to_use": [
#                             {
#                                 "tool_id": 2,
#                                 "tool_name": "store-video-info",
#                                 "tool_params": {
#                                     "items": [
#                                         {
#                                             "field_name": "session_id",
#                                             "data_type": "string",
#                                             "field_value": "test-123"
#                                         },
#                                         {
#                                             "field_name": "video_type",
#                                             "data_type": "string",
#                                             "field_value": "YouTube"
#                                         },
#                                         {
#                                             "field_name": "topic",
#                                             "data_type": "string",
#                                             "field_value": "AI in Healthcare"
#                                         },
#                                         {
#                                             "field_name": "duration",
#                                             "data_type": "string",
#                                             "field_value": "30 minutes"
#                                         },
#                                         {
#                                             "field_name": "category",
#                                             "data_type": "string",
#                                             "field_value": "Educational"
#                                         },
#                                         {
#                                             "field_name": "speaker",
#                                             "data_type": "string",
#                                             "field_value": "Narrator"
#                                         },
#                                     ]
#                                 }
#                             }
#                         ],
#                         "input_data": [
#                         {
#                             "from": "gathering-informationr",
#                             "data_type": "object"
#                         }
#                         ],
#                         "output_data": []  
#                     },
#                 "end": True
#             }
#         ]
#     }
    

#         engine = EnhancedWorkflowEngine(workflow)
#         print("Engine initialized:", engine)  # Debug print

#         result = await engine.execute()
#         print("Execution result:", result)

#     asyncio.run(main())
