"""The AI choices the setup offers by name. A choice is only a starting point for the `providers` entry in the config.

`tested` means a real answer with tools has been seen through Goop; every other choice is shown as experimental until it has.
Model names are never listed here: they change, so they are read from the service itself."""

OWN_RULES = "This service has its own age rules. A grown-up should read them."
PAY = "Needs an account and a key. May cost money."
LOCAL = "Free. Stays on this computer. Needs a big download, and may be slow."


def preset(label, kind, base_url="", key_page="", cost=PAY, age=OWN_RULES, tested=False):
    return {"label": label, "kind": kind, "base_url": base_url, "key_page": key_page, "cost": cost, "age": age, "tested": tested}


# kind: "claude" (its own program and sign-in), "online" (address + key), "local" (a program on this computer), "custom"
PRESETS = {
    "claude": preset("Claude", "claude", cost="Needs a Claude account. Paid. Can build 3D lessons.",
                     age="Claude accounts are for adults (18+) and can't be shared.", tested=True),
    "openai": preset("OpenAI", "online", "https://api.openai.com/v1", "https://platform.openai.com/api-keys"),
    "gemini": preset("Gemini", "online", "https://generativelanguage.googleapis.com/v1beta/openai", "https://aistudio.google.com/apikey"),
    "grok": preset("Grok", "online", "https://api.x.ai/v1", "https://console.x.ai"),
    "openrouter": preset("OpenRouter", "online", "https://openrouter.ai/api/v1", "https://openrouter.ai/keys"),
    "ollama": preset("Ollama", "local", "http://localhost:11434/v1", cost=LOCAL, age=""),
    "lmstudio": preset("LM Studio", "local", "http://localhost:1234/v1", cost=LOCAL, age=""),
    "custom": preset("Another address", "custom", cost="Whatever that service asks."),
}
