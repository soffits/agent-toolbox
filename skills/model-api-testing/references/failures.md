# Diagnosing a failing provider

1. Read the client's log for the exact session: model, resolved base URL, transport and HTTP error. Then reproduce the client's actual request path, not the one the provider's name suggests.
2. A plain `404 page not found`: compare a small set of plausible protocol and path combinations on the same host. Adding `/v1` to an OpenAI request still leaves it an OpenAI request. Change only the in-memory test request, never the saved provider.
3. Once one route works, hold its protocol, key and prompt fixed and compare the failing model with a representative model. This separates a client routing problem from a model-specific backend failure.
4. Keep route-not-found, authentication, model or channel availability, gateway 5xx and network failures apart. Retry a transient gateway or no-channel failure once before describing it; a 502 alone says nothing about the backend cause or the key.
5. One model's result says nothing about the others on the same provider; report each.
