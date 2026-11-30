"""
common.py: shared model setup for the whole project.

What it does:
  - loads the API key from env/.env, so the key never appears in the code
  - creates the Anthropic SDK client once
  - provides call_model(), the single function every model call goes through

Why it exists: one place for setup means one place to change the model,
add logging, or add cost limits later.
"""

import os  # read environment variables, like the API key

import anthropic                 # the Anthropic SDK
from dotenv import load_dotenv   # loads variables from the .env file

from use_case_router.infra.data_io import ENV_FILE

# Load the key BEFORE creating the client, so the variable exists when we read it.
load_dotenv(ENV_FILE)
API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not API_KEY:
    raise RuntimeError("ANTHROPIC_API_KEY is not set")  # fail fast with a clear message

client = anthropic.Anthropic(api_key=API_KEY)  # created once, reused for every call
MODEL = "claude-haiku-5-5"  # if this errors, check the docs' models page for the current name


def call_model(messages, system=None, tools=None, max_tokens=1000, temperature=None):
    kwargs = {"model": MODEL, "max_tokens": max_tokens, "messages": messages}
    if system:
        kwargs["system"] = system
    if tools:
        kwargs["tools"] = tools
    if temperature is not None:
        kwargs["temperature"] = temperature  # check the docs for the supported range
    message = client.messages.create(**kwargs)
    print(f"[usage] in={message.usage.input_tokens} out={message.usage.output_tokens} stop={message.stop_reason}")
    return message


def text_of(message):
    return "".join(b.text for b in message.content if b.type == "text")
