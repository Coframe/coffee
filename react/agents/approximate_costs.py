import tiktoken

# TODO: use langchain if we will use it for future agents
MODEL_COST_PER_1K_TOKENS = {
    # GPT-4 input
    "gpt-4": 0.03,
    "gpt-4-0314": 0.03,
    "gpt-4-0613": 0.03,
    "gpt-4-32k": 0.06,
    "gpt-4-32k-0314": 0.06,
    "gpt-4-32k-0613": 0.06,
    "gpt-4-vision-preview": 0.01,
    "gpt-4-1106-preview": 0.01,
    # GPT-4 output
    "gpt-4-completion": 0.06,
    "gpt-4-0314-completion": 0.06,
    "gpt-4-0613-completion": 0.06,
    "gpt-4-32k-completion": 0.12,
    "gpt-4-32k-0314-completion": 0.12,
    "gpt-4-32k-0613-completion": 0.12,
    "gpt-4-vision-preview-completion": 0.03,
    "gpt-4-1106-preview-completion": 0.03,
    # GPT-5.6 Sol (standard tier): $5 / 1M input, $30 / 1M output
    "gpt-5.6-sol": 0.005,
    "gpt-5.6-sol-completion": 0.03,
    # GPT-3.5 input
    "gpt-3.5-turbo": 0.0015,
    "gpt-3.5-turbo-0301": 0.0015,
    "gpt-3.5-turbo-0613": 0.0015,
    "gpt-3.5-turbo-1106": 0.001,
    "gpt-3.5-turbo-instruct": 0.0015,
    "gpt-3.5-turbo-16k": 0.003,
    "gpt-3.5-turbo-16k-0613": 0.003,
    # GPT-3.5 output
    "gpt-3.5-turbo-completion": 0.002,
    "gpt-3.5-turbo-0301-completion": 0.002,
    "gpt-3.5-turbo-0613-completion": 0.002,
    "gpt-3.5-turbo-1106-completion": 0.002,
    "gpt-3.5-turbo-instruct-completion": 0.002,
    "gpt-3.5-turbo-16k-completion": 0.004,
    "gpt-3.5-turbo-16k-0613-completion": 0.004,
}


def _encoding_for(model):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        # Older tiktoken releases don't know newer model names.
        # GPT-4o and later models use o200k_base.
        return tiktoken.get_encoding("o200k_base")


def approximate_costs(fx_args, full_response):
    encoding = _encoding_for(fx_args["model"])
    input_tokens = 0
    for message in fx_args["messages"]:
        input_tokens += 3 + len(encoding.encode(message["content"]))
    output_tokens = 3 + len(encoding.encode(full_response))
    total_cost = (
        MODEL_COST_PER_1K_TOKENS[fx_args["model"]] * input_tokens / 1000
        + MODEL_COST_PER_1K_TOKENS[fx_args["model"] + "-completion"]
        * output_tokens
        / 1000
    )
    return dict(total_cost=total_cost, total_tokens=input_tokens + output_tokens)
