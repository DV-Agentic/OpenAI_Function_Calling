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

### What happens when `run_conversation` is called

`main()` calls `run_conversation(messages, tools)` with the conversation so far and the tool schemas available to the model. The function then:

1. Sends `messages` and `tools` to `openai/gpt-4o-mini` with `tool_choice="auto"`.
2. If the assistant returns ordinary text without tool calls, returns that text immediately. If it returns neither text nor tool calls, raises a `RuntimeError`.
3. If there are tool calls, appends the assistant tool-call message to the supplied `messages` list. For each call, it parses the JSON arguments, finds the named Python function in an allow-list, executes it, and appends the JSON result as a `role: "tool"` message with the matching `tool_call_id`.
4. Sends the updated conversation in a second model request and returns the assistant's text. It raises a `RuntimeError` if that response has no text.

The model only requests tools; Python executes them. Unknown tool names raise `ValueError`, and errors from JSON parsing or a tool implementation are not swallowed. The function can execute multiple tool calls from the first response, but the second request does not include tools, so it does not support additional tool-call rounds. The SDK uses the current `tools` and `tool_choice` fields; the older `functions` and `function_call` fields are deprecated.

## Benefits of using tools

- **Reliable execution:** Python performs operations such as arithmetic and unit conversion deterministically instead of relying on the model to calculate them in text.
- **Access to application capabilities:** tools can connect model requests to data or services the application provides. In this demo, weather comes from hard-coded sample data; connecting a real weather service would require implementing that integration.
- **Structured requests:** the model returns a tool name and arguments that the application can parse and handle.
- **Application control:** the application chooses which tools are available and maps each requested name to an allowed Python function.

Tool calling does not make model-provided arguments trustworthy. Validate inputs and apply authorization checks before executing tools, especially when they can access private data or cause side effects.

## Drawbacks of not using tools

Without tool definitions, the model can only generate a text response. It cannot run the application's Python functions, retrieve application data, or invoke an external service. It may still attempt calculations from its learned capabilities, but those results are not verified by the application's code; for facts it cannot access, it may decline or produce an unsupported guess.

**Example:** For “Add 5 and 3, convert 10 meters to feet, and tell me the weather in London,” a model without tools might answer `8` and about `32.81 feet`, but it cannot call `get_weather`. Any claim about London's weather would not come from this demo's weather data. With the weather tool enabled, the application returns its fixed sample for London (18°C, 65% humidity, cloudy)—not live conditions.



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
