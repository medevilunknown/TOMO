"""Settings, read once from the environment."""


class BadSetting(Exception):
    pass


class Settings:
    def __init__(self, host, port, data_dir, tokens, request_timeout, shutdown_grace):
        self.host = host
        self.port = port
        self.data_dir = data_dir
        self.tokens = tokens
        self.request_timeout = request_timeout
        self.shutdown_grace = shutdown_grace


def _seconds(env, name, minimum):
    text = env.get(name, "10").strip()
    try:
        value = float(text)
    except ValueError:
        value = -1
    if not minimum <= value <= 86400:
        raise BadSetting("%s must be a number of seconds" % name)
    return value


def load(env):
    port = env.get("PORT", "8080").strip()
    if not (port.isascii() and port.isdigit() and int(port) <= 65535):
        raise BadSetting("PORT must be a port number")
    data_dir = env.get("DATA_DIR", "").strip()
    if not data_dir:
        raise BadSetting("DATA_DIR is required")
    if not env.get("API_TOKENS", "").strip():
        raise BadSetting("API_TOKENS is required")
    tokens = {}
    for pair in env["API_TOKENS"].split(","):
        name, _, token = (part.strip() for part in pair.partition(":"))
        if not name or not token or token in tokens:
            raise BadSetting("API_TOKENS must be name:token pairs separated by commas, "
                             "each with its own token")
        tokens[token] = name
    return Settings(env.get("HOST", "").strip() or "127.0.0.1", int(port), data_dir, tokens,
                    _seconds(env, "REQUEST_TIMEOUT", 0.001), _seconds(env, "SHUTDOWN_GRACE", 0))
