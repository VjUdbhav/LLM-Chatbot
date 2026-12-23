import time
import os
from typing import Generator, Optional
from openai import OpenAI, APIError, RateLimitError, APIConnectionError
from chatbot.tools import TOOLS_SCHEMA, execute_tool_call
from dotenv import load_dotenv

load_dotenv()

class ChatClient:

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        # Accepts either the resource endpoint or the project endpoint
        endpoint = os.environ["AZURE_ENDPOINT"]
        resource = endpoint.split("/api/projects")[0].split("/openai")[0].rstrip("/")
        self.client = OpenAI(api_key=api_key, base_url=f"{resource}/openai/v1/")
        # Azure expects your deployment name here
        self.model = os.getenv("AZURE_DEPLOYMENT", model)
        # Populated after each stream_response() call completes, since
        # usage stats only arrive once the full response is known.
        self.last_usage = {"input_tokens": 0, "output_tokens": 0}

    def stream_response(
        self,
        messages: list,
        use_tools: bool = True,
        max_retries: int = 3,
    ) -> Generator[str, None, None]:
        working_messages = list(messages)  # local copy; don't mutate caller's list

        while True:
            stream = self._call_with_retry(
                working_messages, use_tools=use_tools, max_retries=max_retries
            )

            text_so_far = ""
            tool_calls = {}  # index -> {id, name, arguments}
            usage = None

            for chunk in stream:
                if chunk.usage:
                    usage = chunk.usage

                if not chunk.choices:
                    continue

                delta = chunk.choices[0].delta

                if delta.content:
                    text_so_far += delta.content
                    yield delta.content

                if delta.tool_calls:
                    for tc_delta in delta.tool_calls:
                        idx = tc_delta.index
                        if idx not in tool_calls:
                            tool_calls[idx] = {
                                "id": "",
                                "name": "",
                                "arguments": "",
                            }
                        if tc_delta.id:
                            tool_calls[idx]["id"] = tc_delta.id
                        if tc_delta.function.name:
                            tool_calls[idx]["name"] += tc_delta.function.name
                        if tc_delta.function.arguments:
                            tool_calls[idx]["arguments"] += (
                                tc_delta.function.arguments
                            )

            if usage:
                self.last_usage = {
                    "input_tokens": usage.prompt_tokens,
                    "output_tokens": usage.completion_tokens,
                }

            if not tool_calls:
                # Plain text answer - already streamed above.
                return

            working_messages.append(
                {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": tc["arguments"],
                            },
                        }
                        for tc in tool_calls.values()
                    ],
                }
            )

            # Run each tool locally and append its result to history.
            for tc in tool_calls.values():
                yield f"\n\n_Using tool: `{tc['name']}`..._\n\n"
                result = execute_tool_call(tc["name"], tc["arguments"])
                working_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result,
                    }
                )

    def _call_with_retry(self, messages: list, use_tools: bool, max_retries: int):
        last_error: Optional[Exception] = None

        for attempt in range(max_retries):
            try:
                kwargs = dict(
                    model=self.model,
                    messages=messages,
                    stream=True,
                    stream_options={"include_usage": True},
                )
                if use_tools:
                    kwargs["tools"] = TOOLS_SCHEMA
                    kwargs["tool_choice"] = "auto"

                return self.client.chat.completions.create(**kwargs)

            except RateLimitError as e:
                last_error = e
                time.sleep(2**attempt)  # 1s, 2s, 4s
            except APIConnectionError as e:
                last_error = e
                time.sleep(2**attempt)
            except APIError as e:
                # Non-retryable API errors (e.g. bad request) - fail fast.
                raise RuntimeError(f"OpenAI API error: {e}") from e

        raise RuntimeError(
            f"Failed after {max_retries} retries. Last error: {last_error}"
        )
