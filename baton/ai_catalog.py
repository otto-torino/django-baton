"""Model discovery shared by admin forms, configuration and AI requests."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

import requests
from django.core.cache import cache
from django.utils.module_loading import import_string
from django.utils.translation import gettext as _, gettext_noop

from .config import get_config

FEATURES: dict[str, tuple[str, tuple[str, ...]]] = {
    "TRANSLATIONS": (gettext_noop("Translations"), ("text",)),
    "SUMMARIZATIONS": (gettext_noop("Summaries"), ("text",)),
    "CORRECTIONS": (gettext_noop("Corrections"), ("text",)),
    "VISION": (gettext_noop("Image alt texts"), ("vision",)),
    "TAG_SUGGESTIONS": (gettext_noop("Tag suggestions"), ("text", "json")),
    "IMAGES": (gettext_noop("Image generation"), ("image_generation",)),
}


class AIModelUnavailable(Exception):
    """The selected model cannot be used; never substitute another provider."""


@dataclass(frozen=True)
class ModelCatalog:
    models: tuple[dict[str, Any], ...] = ()
    stale: bool = False
    error: str = ""

    def resolve(self, identifier: str, feature: str) -> dict[str, Any] | None:
        # Bare codes are accepted only when unambiguous, as on the service.
        if not isinstance(identifier, str) or not identifier:
            return None
        matches = [model for model in self.models if
                   model["id"] == identifier or (":" not in identifier and model["code"] == identifier)]
        if len(matches) != 1:
            return None
        model = matches[0]
        return model if set(FEATURES[feature][1]) <= set(model["capabilities"]) else None

    def choices(self, feature: str) -> list[tuple[str, str]]:
        required = set(FEATURES[feature][1])
        return [(model["id"], f'{model["label"]} ({model["provider"]})')
                for model in self.models if required <= set(model["capabilities"])]


def configured_models(ai_config: dict[str, Any] | None = None) -> dict[str, str]:
    """The model of each feature, empty when none is chosen: there is no
    default model, a feature without one is off."""
    config = (get_config("AI") or {}) if ai_config is None else ai_config
    chosen = import_string(config["MODELS"])() if config.get("MODELS") else config
    return {f"{feature}_MODEL": chosen.get(f"{feature}_MODEL") or "" for feature in FEATURES}


def _validate_catalog(payload: Any) -> tuple[dict[str, Any], ...]:
    if not isinstance(payload, dict) or not isinstance(payload.get("models"), list):
        raise ValueError("Invalid model catalog")
    models = payload["models"]
    identifiers = set()
    for model in models:
        if not isinstance(model, dict) or not all(isinstance(model.get(key), str) and model[key]
                                                for key in ("id", "provider", "code", "label")):
            raise ValueError("Invalid catalog model")
        if model["id"] != f'{model["provider"]}:{model["code"]}' or model["id"] in identifiers:
            raise ValueError("Invalid or duplicate model ID")
        if not isinstance(model.get("capabilities"), list) or not all(isinstance(c, str) for c in model["capabilities"]):
            raise ValueError("Invalid model capabilities")
        identifiers.add(model["id"])
    return tuple(models)


def get_model_catalog() -> ModelCatalog:
    """The models of the catalog of the service, the ones configured in its
    admin: the only source of the models of Baton AI."""
    config = get_config("AI") or {}
    # Import lazily: views also use the catalog to validate outgoing requests.
    from .views import BATON_AI_API_BASE_PATH, get_baton_ai_headers

    client_id, secret = get_config("BATON_CLIENT_ID"), get_config("BATON_CLIENT_SECRET")
    if not client_id or not secret:
        return ModelCatalog(error=_("Baton AI credentials are not configured."))
    identity = hashlib.sha256(f"{BATON_AI_API_BASE_PATH}|{client_id}|{secret}".encode()).hexdigest()
    key = f"baton:ai:catalog:{identity}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    headers, _error = get_baton_ai_headers()
    try:
        response = requests.get(f"{BATON_AI_API_BASE_PATH.rstrip('/')}/models/", headers=headers,
                                timeout=config.get("CATALOG_TIMEOUT", 3))
        response.raise_for_status()
        result = ModelCatalog(_validate_catalog(response.json()))
    except (requests.RequestException, ValueError):
        previous = cache.get(key + ":last-success")
        result = ModelCatalog(previous.models if previous else (), stale=previous is not None,
                              error=_("The AI model catalog is temporarily unavailable."))
        # Back off failed requests; preserve the last successful catalog, even an empty one.
        cache.set(key, result, timeout=30)
        return result
    cache.set(key + ":last-success", result, timeout=None)
    cache.set(key, result, timeout=config.get("CATALOG_CACHE_TIMEOUT", 900))
    return result


def model_problem(identifier: str, feature: str) -> str:
    if not identifier:
        return _('%(feature)s: no AI model is selected, so this AI feature is off. Choose a model in settings.') % {
            "feature": _(FEATURES[feature][0]),
        }
    return _('%(feature)s: the model "%(model)s" is unavailable or incompatible. This AI feature is unavailable. Retry later or choose another model in settings.') % {
        "feature": _(FEATURES[feature][0]), "model": identifier,
    }


def model_status(models: dict[str, str]) -> tuple[list[str], list[str]]:
    catalog = get_model_catalog()
    unavailable, warnings = [], []
    config = get_config("AI") or {}
    if catalog.error:
        explanation = (_("Using the last successfully retrieved catalog.") if catalog.stale else
                       _("AI features are unavailable until the catalog can be retrieved. No model selection has been changed."))
        warnings.append(catalog.error + " " + explanation)
    for feature in FEATURES:
        if feature in ("TRANSLATIONS", "CORRECTIONS") and not config.get(f"ENABLE_{feature}", False):
            continue
        if feature == "IMAGES" and not config.get("ENABLE_IMAGE_GENERATION", True):
            continue
        identifier = models[f"{feature}_MODEL"]
        if not identifier:
            # No model chosen: the feature is off, as the project wants.
            unavailable.append(feature)
            continue
        if not catalog.resolve(identifier, feature):
            unavailable.append(feature)
            # Without a successful catalog we cannot claim that any specific
            # model has been removed. The catalog warning covers this case.
            if not catalog.error or catalog.stale:
                warnings.append(model_problem(identifier, feature))
    return unavailable, warnings
