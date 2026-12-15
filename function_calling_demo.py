from openai import OpenAI
from dotenv import load_dotenv
import json
import os
from pathlib import Path
from typing import Dict, Any, List

load_dotenv(Path(__file__).resolve().parent / ".env")
api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError("Set OPENROUTER_API_KEY in .env.")

client = OpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1",
)


#example 1 get weather data from a weather API


def get_weather(location: str, unit: str="celsius") -> Dict[str, Any]:
    # This is a placeholder implementation - replace with actual weather API call
    #mock function to simulate getting weather data
    mock_weather_data= {
        "New York"  : {"temperature": 22, "humidity": 55, "condition": "Sunny"},
        "London"    : {"temperature": 18, "humidity": 65, "condition": "Cloudy"},
        "Tokyo"     : {"temperature": 27, "humidity": 70, "condition": "Rainy"}
    }
    weather_data = mock_weather_data.get(location, {"temperature": 25, "humidity": 60, "condition": "Unknown"})
    if unit == "fahrenheit":
        weather_data["temperature"] = weather_data["temperature"] * 9/5 + 32
    return {
        "location": location, 
        "temperature": weather_data["temperature"], 
        "humidity": weather_data["humidity"], 
        "condition": weather_data["condition"],
        "unit": unit     
        }

calculator_function = {
    "name": "calculator",
    "description": "Perform basic arithmetic operations.",
    "parameters": {
        "type": "object",
        "properties": {
            "operation": {
                "type": "string",
                "enum": ["add", "subtract", "multiply", "divide"],
                "description": "The arithmetic operation to perform."
            },
            "num1": {
                "type": "number",
                "description": "The first number."
            },
            "num2": {
                "type": "number",
                "description": "The second number."
            }
        },
        "required": ["operation", "num1", "num2"]
    }
}

converter_function = {
    "name": "converter",
    "description": "Convert between different units of measurement.",
    "parameters": {
        "type": "object",
        "properties": {
            "value": {
                "type": "number",
                "description": "The value to convert."
            },
            "from_unit": {
                "type": "string",
                "description": "The unit to convert from."
            },
            "to_unit": {
                "type": "string",
                "description": "The unit to convert to."
            }
        },
        "required": ["value", "from_unit", "to_unit"]
    }
}


def run_conversation(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> str:
    """Run a conversation with tool calling using the OpenAI API."""
    available_functions = {"get_weather": get_weather}

    response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )

    response_message = response.choices[0].message

    if not response_message.tool_calls:
        if response_message.content is None:
            raise RuntimeError("The assistant returned no content or tool calls.")
        return response_message.content

    messages.append(response_message.model_dump(exclude_none=True))

    for tool_call in response_message.tool_calls:
        function_name = tool_call.function.name
        function_args = json.loads(tool_call.function.arguments)
        function_to_call = available_functions.get(function_name)
        if function_to_call is None:
            raise ValueError(f"Unknown tool requested: {function_name}")
        function_response = function_to_call(**function_args)

        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(function_response)
            }
        )

    second_response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        messages=messages
    )
    content = second_response.choices[0].message.content
    if content is None:
        raise RuntimeError("The assistant returned no content after tool execution.")
    return content


def main():
    print("Welcome to the OpenAI Function Calling Demo!")

    print("You can ask for the weather, perform calculations, or convert units.")

    weather_messages = [
        {"role": "user", "content": "What's the weather like in New York and tokyo?"}
    ]
    result = run_conversation(weather_messages, [weather_tool])
    print(f"User: {weather_messages[0]['content']}")
    print(f"Assistant: {result}")

#function schema for openai model

weather_tool = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather for a given location.",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The location to get the weather for."
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "The unit of temperature to return."
                }
            },
            "required": ["location"]
        }
    }
}

if __name__ == "__main__":
    main()