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

def calculator(operation: str, num1: float, num2: float) -> Dict[str, Any]:
    """Perform a basic arithmetic operation requested by the model."""
    if operation == "add":
        result = num1 + num2
    elif operation == "subtract":
        result = num1 - num2
    elif operation == "multiply":
        result = num1 * num2
    elif operation == "divide":
        if num2 == 0:
            raise ValueError("Cannot divide by zero.")
        result = num1 / num2
    else:
        raise ValueError(f"Unsupported calculator operation: {operation}")
    return {"operation": operation, "result": result}


def convert_units(value: float, from_unit: str, to_unit: str) -> Dict[str, Any]:
    """Convert a length between meters and feet."""
    meters_per_unit = {
        "m": 1.0,
        "meter": 1.0,
        "meters": 1.0,
        "ft": 0.3048,
        "foot": 0.3048,
        "feet": 0.3048,
    }
    from_key = from_unit.strip().lower()
    to_key = to_unit.strip().lower()
    if from_key not in meters_per_unit or to_key not in meters_per_unit:
        raise ValueError("Supported units are meters and feet.")

    result = value * meters_per_unit[from_key] / meters_per_unit[to_key]
    return {
        "value": value,
        "from_unit": from_unit,
        "to_unit": to_unit,
        "result": result,
    }


calculator_tool = {
    "type": "function",
    "function": {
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
}

converter_tool = {
    "type": "function",
    "function": {
        "name": "converter",
        "description": "Convert a length between meters and feet.",
        "parameters": {
            "type": "object",
            "properties": {
                "value": {
                    "type": "number",
                    "description": "The length value to convert."
                },
                "from_unit": {
                    "type": "string",
                    "enum": ["meters", "feet"],
                    "description": "The unit to convert from."
                },
                "to_unit": {
                    "type": "string",
                    "enum": ["meters", "feet"],
                    "description": "The unit to convert to."
                }
            },
            "required": ["value", "from_unit", "to_unit"]
        }
    }
}


def run_conversation(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> str:
    """Run a conversation with tool calling using the OpenAI API."""
    available_functions = {
        "get_weather": get_weather,
        "calculator": calculator,
        "converter": convert_units,
    }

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



def main():
    print("Welcome to the OpenAI Function Calling Demo!")

    print("You can ask for the weather, perform calculations, or convert units.")

    weather_messages = [
        {"role": "user", "content": "What's the weather like in New York and tokyo?"}
    ]
    # result = run_conversation(weather_messages, [weather_tool])
    # print(f"User: {weather_messages[0]['content']}")
    # print(f"Assistant: {result}")

    print("Calculator Example:")

    calculator_messages = [
        {"role": "user", "content": "Can you add 5 and 3 for me, and convert 10 meters to feet? and, whats the weather in London?"}
    ]
    result = run_conversation(
        calculator_messages,
        [calculator_tool, converter_tool, weather_tool]
    )
    print(f"User: {calculator_messages[0]['content']}")
    print(f"Assistant: {result}")


if __name__ == "__main__":
    main()