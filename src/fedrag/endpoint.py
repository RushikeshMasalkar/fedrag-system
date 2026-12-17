"""Loopback-only transport shared by generation and the connectivity check."""

import ipaddress
import os

import httpx


def model_id(synthesis=False) -> str:
    if synthesis:
        return os.getenv("SYNTH_MODEL", "")
    return os.getenv("LM_STUDIO_MODEL") or os.getenv("LM_MODEL") or ""


def client(synthesis=False) -> httpx.Client:
    if synthesis:
        raw = os.getenv("SYNTH_URL", "")
    else:
        raw = (
            os.getenv("LM_STUDIO_BASE_URL")
            or os.getenv("LM_URL")
            or "http://127.0.0.1:1234/v1"
        )
    token = None if synthesis else os.getenv("LM_STUDIO_API_KEY")
    return loopback_client(raw, token)


def loopback_client(raw: str, token: str | None = None) -> httpx.Client:
    try:
        url = httpx.URL(raw)
        if (
            url.scheme not in ("http", "https")
            or not ipaddress.ip_address(url.host).is_loopback
            or url.userinfo
            or url.query
            or url.fragment
        ):
            raise ValueError
    except (ValueError, httpx.InvalidURL):
        raise ValueError(
            "Inference URL requires a numeric loopback host without credentials, query or fragment."
        ) from None
    return httpx.Client(
        base_url=url,
        headers={"Authorization": f"Bearer {token}"} if token else {},
        trust_env=False,
        follow_redirects=False,
        timeout=httpx.Timeout(180, connect=5),
    )


def request(api: httpx.Client, method: str, path: str, **kwargs) -> dict:
    try:
        response = api.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Local inference returned HTTP {exc.response.status_code}. Check the model, API key and base path."
        ) from None
    except httpx.RequestError:
        raise RuntimeError(
            "Local inference connection failed or timed out. Check the server and WSL networking."
        ) from None
    except ValueError:
        raise RuntimeError("Invalid JSON from local inference server.") from None


def models_available(api: httpx.Client) -> list[str]:
    try:
        return [
            entry["id"] for entry in request(api, "GET", "models", timeout=5)["data"]
        ]
    except (TypeError, KeyError):
        raise ValueError("Invalid model list from local inference server.") from None
