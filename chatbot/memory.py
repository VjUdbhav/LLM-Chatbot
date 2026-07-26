from typing import List, Dict, Optional


class ConversationMemory:

    def __init__(self, system_prompt: str):
        # The system prompt defines the assistant's persona/behavior.
        # It always stays at index 0 of the history.
        self.system_prompt = system_prompt
        self.messages: List[Dict[str, str]] = [
            {"role": "system", "content": system_prompt}
        ]

    def add_user_message(self, content: str) -> None:

        self.messages.append({"role": "user", "content": content})

    def add_assistant_message(self, content: str) -> None:

        self.messages.append({"role": "assistant", "content": content})

    def add_tool_result(self, tool_call_id: str, tool_name: str, content: str) -> None:

        self.messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "name": tool_name,
                "content": content,
            }
        )

    def add_assistant_tool_calls(self, tool_calls) -> None:

        self.messages.append(
            {
                "role": "assistant",
                "content": None,
                "tool_calls": tool_calls,
            }
        )

    def get_history(self) -> List[Dict]:
        return self.messages

    def reset(self, new_system_prompt: Optional[str] = None) -> None:
        self.system_prompt = new_system_prompt or self.system_prompt
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def message_count(self) -> int:
        return len(self.messages) - 1
