from llm.base import ChatMessage
from prompts.templates import COMPACT_ANCHOR_TEMPLATE, EMPTY_REPO_CONTEXT_NOTE, FIRST_REVIEW_USER_TEMPLATE, SYSTEM_PROMPT

def trim_conversation(conversation: list[dict], max_messages: int) -> list[dict]:
    """ Keep the opening message plus the most recent messages"""
    if len(conversation) <= max_messages:
        return list(conversation) 
    
    return [conversation[0], *conversation[-(max_messages-1):]]

def build_compact_anchor(
    function_code: str, 
    file_path: str, 
    language: str,
) -> dict: 
    return {
        "role": "user",
        "content": COMPACT_ANCHOR_TEMPLATE.format(
            function_code=function_code,
            file_path=file_path,
            language=language,
        )
    }


def build_messages(
    conversation: list[dict],
    repo_context: str,
    function_code: str,
    file_path: str,
    language: str,
    user_reply: str | None = None,
) -> list[dict]:
    """
    First turn: build the opening message with repo context + function.
    Subsequent turns: append the new user reply to the existing history.
    """
    if not conversation:
        # First turn — inject the repository context and target function upfront
        first_message = FIRST_REVIEW_USER_TEMPLATE.format(
            repo_context=repo_context or EMPTY_REPO_CONTEXT_NOTE,
            file_path=file_path,
            language=language,
            function_code=function_code,
        )
        return [{"role": "user", "content": first_message}]
    
    trimmed_conversation = trim_conversation(conversation, max_messages=10) 

    messages = [build_compact_anchor(function_code, file_path, language)]

    if len(trimmed_conversation) > 1:
        messages.extend(trimmed_conversation[1:]) 

    if user_reply:
        messages.append({"role": "user", "content": user_reply})
    return messages

def build_llm_messages(
    conversation: list[dict],
    repo_context: str,
    function_code: str,
    file_path: str,
    language: str,
    user_reply: str | None = None,
) -> list[ChatMessage]:
    messages = build_messages(
        conversation, repo_context, function_code, file_path, language, user_reply
    )
    return [
        ChatMessage(role="system", content=SYSTEM_PROMPT),
        *[ChatMessage(role=m["role"], content=m["content"]) for m in messages],
    ]
