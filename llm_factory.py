from langchain_openai import ChatOpenAI
from langchain_perplexity import ChatPerplexity

from config import require_config_value


def create_llm(config):
    provider = config.get("llm", {}).get("provider", "perplexity")

    if provider == "perplexity":
        return ChatPerplexity(
            model=config.get("perplexity", {}).get("model", "sonar-pro"),
            api_key=require_config_value(config, "perplexity", "api_key"),
        )

    if provider == "openai_compatible":
        llm_config = config.get("llm", {})
        return ChatOpenAI(
            model=require_config_value(config, "llm", "model"),
            api_key=require_config_value(config, "llm", "api_key"),
            base_url=require_config_value(config, "llm", "base_url"),
            temperature=llm_config.get("temperature", 0),
        )

    raise ValueError(
        f"Unsupported llm.provider: {provider}. Use 'perplexity' or 'openai_compatible'."
    )

