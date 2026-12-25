"""Local writing model through Ollama. Refuses any address that is not this computer."""
import json
import urllib.error
import urllib.parse
import urllib.request


class ModelUnavailable(RuntimeError):
    pass


class LLM:
    def __init__(self, cfg):
        self.url, self.model = cfg["ollama_url"].rstrip("/"), cfg["model"]
        if urllib.parse.urlsplit(self.url).hostname not in ("127.0.0.1", "localhost", "::1"):
            raise PermissionError("ollama_url must point at this computer; hosted models are not allowed without your approval")
        self._open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

    def writer(self, model):
        """The same local service with the stronger storytelling model, if it is installed."""
        w = object.__new__(LLM)
        w.url, w._open, w.model = self.url, self._open, model
        return w if w.available() else self

    def available(self):
        try:
            with self._open(self.url + "/api/tags", timeout=3) as r:
                return any(m["name"].startswith(self.model) for m in json.load(r)["models"])
        except (OSError, ValueError, KeyError):
            return False

    def ask(self, prompt, schema, system="", temperature=0.3, seed=1, max_tokens=1400):
        body = {"model": self.model, "stream": False, "format": schema, "keep_alive": "10m",
                "options": {"temperature": temperature, "seed": seed, "num_ctx": 8192, "num_predict": max_tokens},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        req = urllib.request.Request(self.url + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            with self._open(req, timeout=1500) as r:
                return json.loads(json.load(r)["message"]["content"])
        except urllib.error.HTTPError as e:
            raise ModelUnavailable(f"Ollama refused the request ({e.code}). Is the model installed? Run: ollama pull {self.model}") from e
        except urllib.error.URLError as e:
            raise ModelUnavailable("Ollama is not running. Open the Ollama app, then retry.") from e

    def unload(self):
        """Give its memory back before rendering."""
        try:
            self._open(urllib.request.Request(self.url + "/api/generate", json.dumps({"model": self.model, "keep_alive": 0}).encode()), timeout=20).read()
        except OSError:
            pass


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props)}


STR, INT = {"type": "string"}, {"type": "integer"}


def arr(items, lo=None, hi=None):
    a = {"type": "array", "items": items}
    if lo is not None:
        a["minItems"] = lo
    if hi is not None:
        a["maxItems"] = hi
    return a
