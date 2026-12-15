# Function Calling with the OpenAI Python SDK

This project demonstrates how an application can let a model request a local function, run that function in Python, and send its result back to the model.

## Provider configuration

The project uses the OpenAI Python SDK, but currently sends requests through OpenRouter:

- API base URL: `https://openrouter.ai/api/v1`
- Model: `openai/gpt-4o-mini`
- Preferred environment variable: `OPENROUTER_API_KEY`

The code also accepts `OPENAI_API_KEY` as a fallback environment variable. If using OpenAI directly instead, configure the OpenAI API key and a model available to your OpenAI account; remove the OpenRouter `base_url` from the client.

## Setup

From PowerShell in the project folder, create the virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create a `.env` file in the project folder with your key:

```dotenv
OPENROUTER_API_KEY=your-openrouter-api-key
```

`.env` is ignored by Git. Keep API keys private and do not commit them.

## Run

Run the demo from PowerShell:

```powershell
.\.venv\Scripts\python.exe .\function_calling_demo.py
```

To run it using VS Code's Play button, select `.venv\Scripts\python.exe` with **Python: Select Interpreter**, then open `function_calling_demo.py` and click **Run Python File**.

The demo makes API requests, which may incur provider charges.

## How tool calling works

In the current code, `weather_tool` declares a function named `get_weather` and describes its parameters with a JSON schema. The application passes the tool definition to the model using `tools` and lets the model decide whether to call it with `tool_choice="auto"`.

The model does not execute Python code. Instead, it returns a tool call containing a function name and JSON arguments. The application:

1. Finds the matching Python function in its allow-listed function map.
2. Parses the arguments and calls the function.
3. Adds the assistant's tool-call message and a `role: "tool"` message containing the result. The tool response includes the matching `tool_call_id`.
4. Sends the updated conversation back to the model to produce a user-facing answer.

This request/execute/respond cycle is implemented by `run_conversation` in `function_calling_demo.py`. The SDK uses the current `tools` and `tool_choice` fields; the older `functions` and `function_call` fields are deprecated.

## Function and tool reference

- `get_weather(location, unit)`: provides the local implementation for the weather tool. It returns sample data for a few cities and converts the temperature to Fahrenheit when requested. It exists to demonstrate how a model-selected tool maps to ordinary Python code; it does not fetch live weather.
- `calculator(operation, num1, num2)`: executes the requested addition, subtraction, multiplication, or division and returns the result. Division by zero and unsupported operations raise errors.
- `convert_units(value, from_unit, to_unit)`: converts lengths between meters and feet, including common singular and abbreviated unit names in direct calls.
- `run_conversation(messages, tools)`: coordinates the model round trip. It sends the available tool schemas, dispatches requested calls to the allow-listed Python functions, returns tool results to the model, and returns the final response.
- `main()`: serves as the demo entry point. Its active prompt asks for `5 + 3`, a conversion of 10 meters to feet, and the weather in London. It passes the calculator, converter, and weather tools to the model, then prints the response. A separate New York/Tokyo weather prompt is currently commented out.
- `weather_tool`: describes `get_weather` to the model, including its name, purpose, and JSON parameter schema. The model uses this schema to decide when and how to request the function.
- `calculator_tool` and `converter_tool`: describe the calculator and converter inputs using the current tool schema and are passed to the model by the demo.

## Demo limitations

- `get_weather` returns hard-coded sample data; it does not call a live weather service.
- The converter currently supports only meters and feet.
- Tool arguments come from a model response. Validate arguments and restrict callable functions before using this pattern with tools that have side effects or access sensitive data.
