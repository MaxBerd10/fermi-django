"""Redis (the cache) holds only the rate-limit counters. If it is down, login and the public forms must still work (without a limit for that time), not answer a 500."""
import copy

import pytest
from django.test import override_settings
from rest_framework.test import APIClient

from config import settings as project_settings


def dead_cache():
    caches = copy.deepcopy(project_settings.CACHES)
    caches["default"]["LOCATION"] = "redis://127.0.0.1:6399/0"  # nothing listens there
    return caches


@pytest.mark.django_db
def test_login_still_answers_when_the_cache_is_down():
    with override_settings(CACHES=dead_cache()):
        response = APIClient(raise_request_exception=False).post("/api/v1/auth/login", {"username": "nobody", "password": "x"}, format="json")
    assert response.status_code in (400, 401), response.status_code


@pytest.mark.django_db
def test_a_public_form_still_answers_when_the_cache_is_down():
    with override_settings(CACHES=dead_cache()):
        response = APIClient(raise_request_exception=False).post("/api/v1/forms/contact", {}, format="json")
    assert response.status_code == 400, response.status_code  # an empty form is refused for its content, not by a crash
