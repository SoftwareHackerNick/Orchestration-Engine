import json
import asyncio
import re
import os
from jsonschema import validate, Draft7Validator
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from contextlib import asynccontextmanager
import json
from client import MCPClient
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_agentchat.ui import Console
from autogen_core import CancellationToken
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv

load_dotenv()

# Load the schema from the JSON file
def load_schema(file_path):
    """
    Loads the JSON schema from the specified file path.
    """
    with open(file_path, 'r') as file:
        return json.load(file)

# Path to the schema.json file
SCHEMA_FILE_PATH = "transition_schema.json"

# Load the schema
ENHANCED_SCHEMA = load_schema(SCHEMA_FILE_PATH)


async def format_schema(input, output, current_tool_params):


    print(f"[INPUT] {input}")
    print(f"[OUTPUT] {output}")
    print(f"[CURRENT_TOOL_PARAMS] {current_tool_params}")

    SYSTEM_MESSAGE = """
    You will be given:
    1. The **input schema** of the tool that will be called.
    2. The **output from the previous server** (if available).
    3. The **explicit params** from the JSON schema, which are absolute and must be used as is.

    Your task is to construct the **params** for the next tool call by following these rules:
    - **Absolute adherence to the JSON schema**: Any params explicitly defined in the schema must be used as given and cannot be modified.
    - **Handling placeholders**: If the JSON schema contains placeholders (e.g., `"field_value": "${user_name}"`), replace them using available data from the previous server output.
    - **Filling missing values**: If the input schema has required fields that are not provided explicitly in the JSON schema, check the previous server’s output for matching fields and use them if available.
    - **No unnecessary modifications**: Do not change, add, or remove explicitly provided values from the schema. Only assist in completing missing params based on available data.

    Output only the final **params** in JSON format, ready for direct use. No explanations or additional comments.
    """

    # Create an agent that uses the OpenAI GPT-4o model.
    model_client = OpenAIChatCompletionClient(
        model="gpt-4o",
        api_key=os.getenv("OPENAI_API_KEY"),
    )
    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        system_message=SYSTEM_MESSAGE,
    )
    response = await agent.on_messages(
        [TextMessage(content=f"""1. the input schema for tool is {input}.
                     2. the output from the previous server is {output}.
                     3. Explicit params from the JSON schema are {current_tool_params}""",
                     source="user")],
        cancellation_token=CancellationToken(),
    )

    # Extract content from chat_message
    message_text = response.chat_message.content  # This contains the JSON string

    # Remove ```json\n and ``` at the beginning and end
    message_text = re.sub(r"^```json\n|\n```$", "", message_text)

    # Parse JSON
    result = json.loads(message_text)

    # print(result)  # Check the parsed output
    return result

async def resolve_switch_case(cases_str: str, end_result_str: str) -> str:
    """
    Calls the switch case agent and returns the raw text response.
    """
    SYSTEM_MESSAGE = """
    You are an expert workflow routing agent. Your task is to evaluate a switch-case routing condition based on the output of a previous tool execution.

    You will be given:
    1.  A list of **cases**, where each case has a **value** (the condition to check for) and a **next_node** (the node to transition to if the condition is met).
    2.  The **output** from the previous tool execution (in JSON format).

    Your objective is to examine the **output** and determine if any of the **case values** are meaningfully present or indicated within the output.

    Follow these steps:
    - Analyze the **output** from the previous tool execution. Understand the information it provides.
    - Compare the **output** against each **case value**. Determine if any case's condition is met by the **output**.  Consider if the **case value** is a substring present in the output, or if the **output** contains data that logically corresponds to the **case value**. You have flexibility in interpreting "meaningfully present" based on the context of the output and case values.
    - If you find a case whose **value** is meaningfully present in the **output**, return the corresponding **next_node** for that case.
    - If none of the **case values** are found to be meaningfully present in the **output**, return "None".

    Output only the **next_node** as a string, or "None" if no case matches. Do not provide any explanations or additional comments.
    """

    # Agent for switch-case evaluation
    model_client = OpenAIChatCompletionClient(
        model="gpt-4o",
        api_key=os.getenv("OPENAI_API_KEY"), 
    )
    agent = AssistantAgent(
        name="switch_case_agent", 
        model_client=model_client,
        system_message=SYSTEM_MESSAGE,
    )

    response = await agent.on_messages(
        [TextMessage(content=f"""Cases to evaluate: {cases_str}.
                     Previous tool output: {end_result_str}""",
                     source="user")],
        cancellation_token=CancellationToken(),
    )

    # Extract content from chat_message and return raw text
    message_text = response.chat_message.content
    return message_text

# ------------------------------------------------------------------------
# 2) THE ENGINE
# ------------------------------------------------------------------------

class EnhancedWorkflowEngine:
    """
    This engine validates the input JSON against the Enhanced Workflow Schema,
    then executes transitions in order, handling reflection loops,
    and switch-case routing.
    """

    def __init__(self, workflow_json: dict):
        self._validate_schema(workflow_json)

        # Build "nodes" and "transitions"
        self.nodes = {n["id"]: n for n in workflow_json["nodes"]}
        transitions_list = workflow_json["transitions"]
        transitions_list.sort(key=lambda s: s["sequence"])
        self.transitions_by_id = {transition["id"]: transition for transition in transitions_list}
        self.schema = workflow_json
        self.node_results = {} 
        # Flags
        self.terminated = False
        self.current_transition_id = None

    def _validate_schema(self, workflow_json: dict):
        """
        Validate the input workflow against the Enhanced Workflow Schema.
        Raises jsonschema.exceptions.ValidationError on failure.
        """
        validator = Draft7Validator(ENHANCED_SCHEMA)
        print("In validate Schema")
        validator.validate(workflow_json)
        print("[INFO] Workflow JSON is valid against the enhanced schema.")

    def _find_initial_transition(self):
        """
        Returns the transition with transition_type='initial' if present,
        otherwise the transition with the smallest sequence number.
        """
        initial_transitions = [s for s in self.transitions_by_id.values() if s["transition_type"] == "initial"]
        if initial_transitions:
            return initial_transitions[0]

        if self.transitions_by_id:
            return sorted(self.transitions_by_id.values(), key=lambda s: s["sequence"])[0]

        return None

    async def _format_tool_parameters(self, node_tool_info: dict, input_data_configs: dict, transition_id: str, current_tool_params: dict) -> dict:
        """
        Format tool parameters using the schema formatter and potentially previous transition results.
        Now receives only transition_id for result access context.
        """
        input_schema = node_tool_info.get("input_schema", {})
        current_previous_results = {}
        
        print(f"[NODE RESULTS] {self.node_results}")
        if input_data_configs:
            # Collect results from ALL specified 'from' transitions
            for input_data_config in input_data_configs:
                from_transition_id = input_data_config.get("from")
                if from_transition_id:
                    result_from_dependency = self.node_results.get(from_transition_id)
                    print(f"[RESULT FROM DEPENDENCY] {from_transition_id}")
                    if result_from_dependency:
                        current_previous_results[from_transition_id] = result_from_dependency # Store by from_transition_id
                        print(f"[PREVIOUS RESULTS] {current_previous_results}")

        try:
            formatted_params = await format_schema(input_schema, current_previous_results, current_tool_params) # Pass previous_transition_result (can be None)
            return formatted_params
        except Exception as e:
            print(f"[ERROR] Failed to format parameters for transition '{transition_id}': {str(e)}")
            return {} # Return empty dict to avoid further issues, or handle differently

    async def _execute_tool(self, server_script_path: str, tool_name: str, tool_parameters: dict, retries: int = 3):
        """Execute tool with retry logic"""
        for attempt in range(retries):
            try:
                async with MCPClient(server_script_path) as client: # Ensure MCPClient is correctly initialized
                    print(f"[INFO] Connected to MCP server at {server_script_path}")
                    result = await client.call_tool(tool_name, tool_parameters)
                    if result and hasattr(result, "content") and isinstance(result.content, list):
                        text_contents = [
                            content.text for content in result.content
                            if hasattr(content, "text") and isinstance(content.text, str)
                        ]
                        if text_contents:
                            print(f"[INFO] Execution Result:\n{text_contents[0]}")
                        else:
                            print("[WARNING] No text results returned")
                    else:
                        print("[ERROR] Invalid or empty result structure")
                    return result

            except Exception as e:
                print(f"[ERROR] Tool call failed on attempt {attempt+1}: {str(e)}")
                if attempt < retries - 1:
                    print("Retrying...")
                    await asyncio.sleep(1)
                else:
                    print("[ERROR] All retries exhausted")
                    raise

    async def execute(self):
        """
        Execute the workflow, handling reflection priority and parallel execution for standard/initial transitions.
        Now correctly handles previous results based on transition dependencies.
        """
        init_transition = self._find_initial_transition()
        if not init_transition:
            print("[ERROR] No initial transition found. Aborting execution.")
            return

        next_transitions_to_execute = [init_transition["id"]]  # Start with initial transition

        while not self.terminated and next_transitions_to_execute:
            current_transition_ids = next_transitions_to_execute
            next_transitions_to_execute = []  # Reset for next iteration
            parallel_tasks = []
            reflection_tasks = []

            for transition_id in current_transition_ids:
                current_transition = self.transitions_by_id[transition_id]
                if current_transition["transition_type"] == "reflection":
                    reflection_tasks.append(self._handle_reflection_logic(current_transition)) # Pass specific previous result
                elif current_transition["transition_type"] in ["initial", "standard"]:
                    parallel_tasks.append(self._execute_standard_or_reflection_transition(current_transition)) # Pass specific previous result
##
                if current_transition.get("end", False):
                    self.terminated = True
                    break  # If any transition is 'end', terminate after processing current batch

            # Execute reflection tasks sequentially first
            for reflection_task in reflection_tasks:
                next_reflection_transitions = await reflection_task  # Await each reflection task
                if next_reflection_transitions:
                    next_transitions_to_execute.extend(next_reflection_transitions)  # Add next reflection transitions

            # Execute parallel tasks concurrently
            if parallel_tasks:
                parallel_results = await asyncio.gather(*parallel_tasks)  # Gather results from parallel tasks
                for next_parallel_transitions in parallel_results:  # Process results from parallel executions
                    if next_parallel_transitions:
                        next_transitions_to_execute.extend(next_parallel_transitions)  # Add next transitions from parallel tasks

            # Resolve and prioritize next set of transitions for the next loop iteration
            next_transitions_to_execute = self._resolve_next_transition(next_transitions_to_execute)

        print("[INFO] Workflow execution completed.")

    async def _execute_standard_or_reflection_transition(self, transition: dict) -> tuple[list[str] | None, any]:
        """
        Executes a 'standard' or 'reflection' transition.
        Assumes each transition in this function executes exactly one node.
        Returns the next transition IDs and the result of the execution.
        Now correctly stores transition-specific results in self.node_results, keyed by transition_id only.
        """
        transition_id = transition["id"]
        transition_type = transition["transition_type"]
        print(f"[EXECUTE] transition '{transition_id}' (type={transition_type})")

        node_info_list = transition.get("node_info", []) # Get node_info as a list (though we expect only one)
        if not node_info_list:
            print(f"[ERROR] No node_info specified for transition '{transition_id}'")
            return None

        node_info = node_info_list
        node_id = node_info.get("node_id")
        tools_to_use = node_info.get("tools_to_use", [])
        output_data_configs = node_info.get("output_data", []) # Get output data configs
        input_data_configs = node_info.get("input_data", [])
        next_transitions = []

        node_details = self.nodes.get(node_id)
        if not node_details:
            print(f"[ERROR] Node details for '{node_id}' not found in schema")
            return None
        server_script_path = node_details.get("server_script_path")
        print(f"[PATH] Server Script Path: {server_script_path}")
        if not server_script_path:
            print(f"[ERROR] No server script path for node '{node_id}'")
            return None
        server_tools_data = node_details.get("server_tools", [])
        print(f"[DATA] Server tools data: {server_tools_data}")
        if not server_tools_data:
            print(f"[ERROR] No server tools defined for node '{node_id}'")
            return None

        for tool_config in tools_to_use:
            tool_id = tool_config.get("tool_id")
            tool_name = tool_config.get("tool_name") # tool name is also available in tool config
            tool_params_config = tool_config.get("tool_params", {"items": []}).get("items")

            print(f"[TOOL PARAMETERS] {tool_params_config}")

            node_tool_info = next((tool for tool in server_tools_data if tool["tool_name"] == tool_name), None) # Find tool by name

            print(f"[NODE TOOL INFO] : {node_tool_info}")

            print(f"[INPUT DATA CONFIG] : {input_data_configs}")

            if not node_tool_info:
                print(f"[ERROR] Tool with name '{tool_name}' not found for node '{node_id}'")
                node_tool_info = next((tool for tool in server_tools_data if tool["tool_id"] == tool_id), None) # Fallback to find tool by id
                print(f"[NODE TOOL INFO 2] : {node_tool_info}")
                if not node_tool_info:
                    print(f"[ERROR] Tool with id '{tool_id}' also not found for node '{node_id}'")
                    continue # Skip to next tool if no tool_info found

            try:
                tool_parameters = await self._format_tool_parameters(node_tool_info, input_data_configs, transition_id, tool_params_config) # Pass node_id and transition_id

                print(f"[INFO] Invoking tool '{tool_name}' (tool_id: {tool_id}) for node '{node_id}' in transition '{transition_id}' with parameters: {tool_parameters}")
                print(f"[PATH] Server Script Path: {server_script_path}")
                execution_result = await self._execute_tool(server_script_path, tool_name, tool_parameters)

                # Store the result in self.node_results, keyed by transition_id only
                self.node_results[transition_id] = execution_result 

            except Exception as e:
                print(f"[ERROR] Tool execution failed for tool '{tool_name}' (tool_id: {tool_id}) in node '{node_id}' of transition '{transition_id}': {str(e)}")
                continue

        # Handle Conditional Routing
        chosen_next_transition = None  # Initialize to None
        conditional_routing = transition.get("conditional_routing")
        conditional_nodes = set() # To keep track of nodes in conditional cases

        if conditional_routing:
            chosen_next_transition = self._evaluate_switch_case(conditional_routing, execution_result)  # Evaluate switch case
            if conditional_routing.get("cases"): # Ensure cases exist before processing
                for case in conditional_routing["cases"]:
                    conditional_nodes.add(case.get("next_node")) # Collect all nodes from conditional cases

        # Handle Output Data Transitions (Unconditional)
        node_output_transitions = [config.get("to") for config in output_data_configs if config.get("to")]
        final_next_transitions = set() # Use set for unique transitions

        if chosen_next_transition:
            final_next_transitions.add(chosen_next_transition) # Add conditionally chosen transition

        # Add unconditional transitions, but only if they are NOT in conditional_nodes
        for output_transition in node_output_transitions:
            if output_transition not in conditional_nodes: # Check if unconditional transition is NOT a conditional node
                final_next_transitions.add(output_transition) # Add unconditional output data transitions


        next_transitions.extend(list(final_next_transitions)) # Convert set to list and extend next_transitions

        return next_transitions

    async def _handle_reflection_logic(self, transition: dict, previous_result) -> tuple[list[str] | None, any]:
        """
        Handles reflection logic.
        """
        reflection_info = transition.get("reflection", {})
        next_transition_candidates =[]
        # Fallback: If reflection was not found in the object
        if not reflection_info:
            next_transition_candidates, result = await self._execute_standard_or_reflection_transition(transition, previous_result)

        iteration_count = reflection_info.get("iteration_count", 0) + 1
        # TODO: set default value for max iterations (currently set as 1)
        max_iterations = reflection_info.get("max_iterations", 1)
        reflection_info["iteration_count"] = iteration_count

        print(f"[REFLECTION] transition '{transition['id']}' iteration {iteration_count}/{max_iterations}.")

        if iteration_count > max_iterations:
            print(f"[INFO] -> Max iterations {max_iterations} reached. Reflection ends.")
            next_transition_candidates, result = await self._execute_standard_or_reflection_transition(transition, previous_result)

        return next_transition_candidates, result

    async def _evaluate_switch_case(self, transition_routing: dict, end_result: any) -> str | None:
        """
        Evaluate switch-case logic using an agent. This function orchestrates the process.
        """
        cases = transition_routing.get("cases", [])
        if not cases:
            print("[WARNING] No cases defined in transition routing.")
            return None

        # Convert end_result to JSON string for agent context
        end_result_str = json.dumps(end_result) if end_result else ""

        # Prepare cases for agent prompt - format cases into a readable string
        cases_str = json.dumps(cases)

        # Call the agent to evaluate switch case (using the separate agent call function)
        agent_response_text = await resolve_switch_case(cases_str, end_result_str)

        # Process the agent's raw text response
        message_text = agent_response_text.strip()
        message_text = re.sub(r"^```json\n|\n```$", "", message_text) # Remove JSON formatting if present
        message_text = message_text.strip() # Remove extra spaces again after json removal

        if message_text.lower() == "none":
            return None
        else:
            return message_text # Agent should return the next_node_id as a string

    def _resolve_next_transition(self, next_node_candidates):
        """
        Resolve next transitions from node candidates, prioritizing reflection transitions and then handling others.
        Returns a list of ALL transition IDs to be executed next, based on the provided node candidates.
        Corrected to return all transitions corresponding to node candidates.
        """
        if not next_node_candidates:
            return []  # No candidates, return empty list

        reflection_transitions = []
        non_reflection_transitions = []

        for next_node_id in next_node_candidates:
            chosen_transition_id = None
            # Find the transition that corresponds to this next_node_id
            for transition_id, transition in self.transitions_by_id.items():
                node_info = transition.get("node_info")
                if node_info and node_info.get("node_id") == next_node_id:
                    chosen_transition_id = transition_id
                    # We do not break here anymore, in case there are multiple transitions for the same node (though schema might not intend this)
                    # If you want to handle only the *first* transition found for a node, you can add a break here.
                    break # Keep break for now, assuming one transition per node_id for 'next_node' routing

            if chosen_transition_id:
                transition = self.transitions_by_id[chosen_transition_id] # Get the transition object
                if transition["transition_type"] == "reflection":
                    reflection_transitions.append(chosen_transition_id)
                else:
                    non_reflection_transitions.append(chosen_transition_id)
            else:
                print(f"[WARNING] No transition found for next_node_candidate '{next_node_id}'.")

        # Prioritize reflection transitions, then non-reflection (for parallel execution in 'execute')
        prioritized_transitions = reflection_transitions + non_reflection_transitions
        print(f"[INFO] Resolved next transitions from nodes: {prioritized_transitions}")
        return prioritized_transitions
    
