def get_stt(cfg):
    if cfg["stt"]["provider"] == "groq":
        from .groq_stt import GroqSTT
        return GroqSTT()
    from .local_stt import LocalSTT
    l = cfg["stt"]["local"]
    return LocalSTT(l["model"], l["device"], l["compute"], l.get("beam", 1))
