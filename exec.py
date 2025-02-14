from fastapi import FastAPI, HTTPException, Request # type: ignore
from pydantic import BaseModel
from typing import Any
import asyncio
import uvicorn
from executor_core import EnhancedWorkflowEngine

app = FastAPI()

# Define request body model
class WorkflowRequest(BaseModel):
    session_id: str
    video_type: str
    topic: str
    duration: str
    category: str
    speaker: str

# Define workflow configuration
def get_workflow(params):
    return {
        "nodes": [
            {
                "id": "gathering-informationr",
                "server_script_path": "https://3897-1-39-25-155.ngrok-free.app/sse",
                "server_tools": [
                    {
                        "tool_id": 1,
                        "tool_name": "gather-video-info",
                        "endpoint": "/video",
                        "input_schema": {
                            "predefined_fields": [
                                {
                                    "field_name": "session_id",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "Session ID for the request"},
                                    "required": True
                                },
                                {
                                    "field_name": "video_type",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The type of video platform."},
                                    "required": True
                                },
                                {
                                    "field_name": "topic",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The topic of the video (max 500 characters)."},
                                    "required": True
                                },
                                {
                                    "field_name": "duration",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The duration of the video."},
                                    "required": True
                                },
                                {
                                    "field_name": "category",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The category of the video."},
                                    "required": True
                                },
                                {
                                    "field_name": "speaker",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The type of speaker in the video."},
                                    "required": True
                                },
                            ]
                        },
                        "output_schema": {
                            "predefined_fields": [
                                {
                                    "field_name": "collected_data",
                                    "data_type": {
                                        "type": "object",
                                        "description": "Collected data object"
                                    }
                                }
                            ]
                        }
                    }   
                ]
                
            },
            {
                "id": "store-info-database",
                "server_script_path": "https://ready-nights-marry.loca.lt/sse",
                "server_tools": [
                    {
                        "tool_id": 2,
                        "tool_name": "store-video-info",
                        "endpoint": "/store",
                        "input_schema": {
                            "predefined_fields": [
                                {
                                    "field_name": "session_id",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "Session ID for the request"},
                                    "required": True
                                },
                                {
                                    "field_name": "video_type",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The type of video platform."},
                                    "required": True
                                },
                                {
                                    "field_name": "topic",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The topic of the video (max 500 characters)."},
                                    "required": True
                                },
                                {
                                    "field_name": "duration",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The duration of the video."},
                                    "required": True
                                },
                                {
                                    "field_name": "category",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The category of the video."},
                                    "required": True
                                },
                                {
                                    "field_name": "speaker",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The type of speaker in the video."},
                                    "required": True
                                },
                                {
                                    "field_name": "username",
                                    "data_type": {
                                        "type": "string", 
                                        "description": "The Username of the user"},
                                    "required": True
                                },
                            ]
                        },
                        "output_schema": {
                            "predefined_fields": [
                                {
                                    "field_name": "storage_status",
                                    "data_type": {
                                        "type": "string",
                                        "description": "prints the status of the stored data"
                                    }
                                }
                            ]
                        }
                    }
                ]
                
            }
        ],
        "transitions": [
            {
                "id": "gather_info_transition",
                "sequence": 1,
                "transition_type": "initial",
                "node_info": {
                    "node_id": "gathering-informationr",
                    "tools_to_use": [
                        {
                            "tool_id": 1,
                            "tool_name": "gather-video-info",
                            "tool_params": {
                            "items": [
                                    {
                                            "field_name": "session_id",
                                            "data_type": "string",
                                            "field_value": params.session_id
                                        },
                                        {
                                            "field_name": "video_type",
                                            "data_type": "string",
                                            "field_value": params.video_type
                                        },
                                        {
                                            "field_name": "topic",
                                            "data_type": "string",
                                            "field_value": params.topic
                                        },
                                        {
                                            "field_name": "duration",
                                            "data_type": "string",
                                            "field_value": params.duration
                                        },
                                        {
                                            "field_name": "category",
                                            "data_type": "string",
                                            "field_value": params.category
                                        },
                                        {
                                            "field_name": "speaker",
                                            "data_type": "string",
                                            "field_value": params.speaker
                                        },   
                                ]
                            }
                        }
                    ],
                    "input_data": [
                    {
                        "from": "Start",
                        "data_type": "object"
                    }
                    ],
                    "output_data": [
                        {
                            "to": "store-info-database",
                            "data_type": "object"
                        }
                    ]

                },
                "end": False
            },
            {
                "id": "store_db_transition",
                "sequence": 2,
                "transition_type": "standard",
                "node_info": {
                        "node_id": "store-info-database",
                        "tools_to_use": [
                            {
                                "tool_id": 2,
                                "tool_name": "store-video-info",
                                "tool_params": {
                                    "items": [
                                        {
                                            "field_name": "session_id",
                                            "data_type": "string",
                                            "field_value": params.session_id
                                        },
                                        {
                                            "field_name": "video_type",
                                            "data_type": "string",
                                            "field_value": params.video_type
                                        },
                                        {
                                            "field_name": "topic",
                                            "data_type": "string",
                                            "field_value": params.topic
                                        },
                                        {
                                            "field_name": "duration",
                                            "data_type": "string",
                                            "field_value": params.duration
                                        },
                                        {
                                            "field_name": "category",
                                            "data_type": "string",
                                            "field_value": params.category
                                        },
                                        {
                                            "field_name": "speaker",
                                            "data_type": "string",
                                            "field_value": params.speaker
                                        },
                                    ]
                                }
                            }
                        ],
                        "input_data": [
                        {
                            "from": "gathering-informationr",
                            "data_type": "object"
                        }
                        ],
                        "output_data": []  
                    },
                "end": True
            }
        ]
    }

# def get_workflow(params):``
#     print("hello")
    
@app.post("/execute")
async def execute_workflow(request: Request):
    """Endpoint to trigger the workflow execution with dynamic parameters."""
    try:
        body = await request.json()
        # print("Received request body:", body)  # Debug print
        # Create an instance of the WorkflowRequest model
        workflow_data = WorkflowRequest(**body)
        workflow = get_workflow(workflow_data)
        # print("Generated Workflow:", workflow)  # Debug print

        engine = EnhancedWorkflowEngine(workflow)
        print("Engine initialized:", engine)  # Debug print

        result = await engine.execute()
        print("Execution result:", result)  # Debug print

        return {"status": "success", "result": result}
    except Exception as e:
        print("Error during execution:", str(e))  # Print error in server logs
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run("exec:app",host="0.0.0.0", port=8080, reload=True)

