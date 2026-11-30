"""The AI choices the setup offers by name. A choice is only a starting point for the `providers` entry in the config.

`status`: "ready" (Claude), "experimental" (a program on this computer: allowed, with a warning), "soon" (online services and other
addresses: shown, but not selectable until they have been tried for real). A hand-written config entry still works.
Model names are never listed here: they change, so they are read from the service itself."""

OWN_RULES = "This service has its own age rules. A grown-up should read them."
PAY = "Needs an account and a key. May cost money."
LOCAL = "Experimental. Free, stays on this computer. Big download, may be slow or get things wrong. No 3D lessons."


def preset(label, kind, base_url="", key_page="", cost=PAY, age=OWN_RULES, status="soon"):
    return {"label": label, "kind": kind, "base_url": base_url, "key_page": key_page, "cost": cost, "age": age, "status": status}


# kind: "claude" (its own program and sign-in), "online" (address + key), "local" (a program on this computer), "custom"
PRESETS = {
    "claude": preset("Claude", "claude", cost="Needs a Claude account. Paid. Can build 3D lessons.",
                     age="Claude accounts are for adults (18+) and can't be shared.", status="ready"),
    "openai": preset("OpenAI", "online", "https://api.openai.com/v1", "https://platform.openai.com/api-keys"),
    "gemini": preset("Gemini", "online", "https://generativelanguage.googleapis.com/v1beta/openai", "https://aistudio.google.com/apikey"),
    "grok": preset("Grok", "online", "https://api.x.ai/v1", "https://console.x.ai"),
    "openrouter": preset("OpenRouter", "online", "https://openrouter.ai/api/v1", "https://openrouter.ai/keys"),
    "ollama": preset("Ollama", "local", "http://localhost:11434/v1", cost=LOCAL, age="", status="experimental"),
    "lmstudio": preset("LM Studio", "local", "http://localhost:1234/v1", cost=LOCAL, age="", status="experimental"),
    "custom": preset("Another address", "custom", cost="Whatever that service asks."),
}
