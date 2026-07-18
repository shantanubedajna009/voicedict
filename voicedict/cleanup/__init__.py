def get_cleanup(cfg):
    """Return a cleanup backend with a .clean(text)->text method."""
    p = cfg["cleanup"]["provider"]
    if p == "ollama":
        from .ollama import OllamaCleanup
        return OllamaCleanup()
    if p == "bedrock":
        from .bedrock import BedrockCleanup
        return BedrockCleanup(cfg["aws"]["region"], cfg["cleanup"]["model"])
    from .passthrough import Passthrough   # "none" (default): paste the raw transcript
    return Passthrough()
