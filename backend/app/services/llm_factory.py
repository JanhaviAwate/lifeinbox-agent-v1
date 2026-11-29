
import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


@lru_cache(maxsize=1)
def get_available_models():
    models = {}

    if os.getenv("GROQ_API_KEY"):
        models["groq"] = ChatGroq(
            model=os.getenv(
                "GROQ_MODEL",
                "openai/gpt-oss-120b",
            ),
            temperature=0,
            max_retries=0,
        )

    if os.getenv("GOOGLE_API_KEY"):
        models["gemini"] = ChatGoogleGenerativeAI(
            model=os.getenv(
                "GEMINI_MODEL",
                "gemini-3.8-flash",
            ),
            temperature=0,
            max_retries=0,
        )

    if os.getenv("OPENAI_API_KEY"):
        models["openai"] = ChatOpenAI(
            model=os.getenv(
                "OPENAI_MODEL",
                "gpt-4o-mini",
            ),
            temperature=0,
            max_retries=0,
        )

    return models


def get_llm():
    models = get_available_models()

    provider_order = os.getenv(
        "LLM_PROVIDER_ORDER",
        "groq,gemini,openai",
    ).split(",")

    ordered_models = [
        models[provider.strip()]
        for provider in provider_order
        if provider.strip() in models
    ]

    if not ordered_models:
        raise RuntimeError(
            "No LLM provider is configured. "
            "Check your API keys in .env"
        )

    primary = ordered_models[0]

    if len(ordered_models) == 1:
        return primary

    return primary.with_fallbacks(
        ordered_models[1:]
    )



def get_structured_llm(schema, method="function_calling"):
    models = get_available_models()

    provider_order = os.getenv(
        "LLM_PROVIDER_ORDER",
        "groq,gemini,openai",
    ).split(",")

    structured_models = [
        models[provider.strip()].with_structured_output(
            schema,
            method=method,
        )
        for provider in provider_order
        if provider.strip() in models
    ]

    if not structured_models:
        raise RuntimeError(
            "No LLM provider is configured."
        )

    primary = structured_models[0]

    if len(structured_models) == 1:
        return primary

    return primary.with_fallbacks(
        structured_models[1:]
    )

