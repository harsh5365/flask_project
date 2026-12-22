"""Run in web with Elasticsearch and Ollama ready. Use an isolated disposable index."""

from uuid import uuid4

import httpx

from app.modules.prompts.entities import Prompt
from app.modules.prompts.message import Message
from app.modules.prompts.repositories.elastic_index import ElasticIndex

index = ElasticIndex()
key = uuid4()
index.url += "-smoke-" + key.hex
older = Prompt(
    key, 1, "First draft", "Explain tulips.", True,
    (Message("user", "Explain tulips."),), (), None,
)
latest = Prompt(
    key, 2, "Interview practice", "Ask me five Python interview questions.", False,
    (Message("user", "Ask me five Python interview questions."),), ("practice",), None,
)
try:
    assert index.index(latest, "alice")
    index.index(older, "alice")
    httpx.post(index.url + "/_refresh").raise_for_status()
    doc = httpx.get(index.url + "/_doc/" + str(key)).raise_for_status().json()
    assert doc["_source"]["tags"] == ["practice"]
    assert doc["_version"] == 2
    assert doc["_source"]["summary"] and doc["_source"]["vector"]
    assert index.search("interview", "bob") == []
    assert index.search("job preparation", "alice") == [(key, 2)]
    print("Local generation, embedding, version fencing and hybrid retrieval passed.")
finally:
    httpx.delete(index.url)
