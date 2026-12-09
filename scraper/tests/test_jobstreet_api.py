"""jobstreet_api's transport: the parts that don't need a real browser."""
import json

import pytest

import jobstreet_api as api


class FakeSession:
    """Stands in for BrowserSession: post() returns a canned (status, text)."""

    def __init__(self, status, body):
        self.status, self.body, self.payloads = status, body, []

    def post(self, payload):
        self.payloads.append(payload)
        text = self.body if isinstance(self.body, str) else json.dumps(self.body)
        return self.status, text


def search_response(jobs, total, token="tok"):
    return {"data": {"jobSearchV7": {
        "results": {"jobs": jobs, "pagination": {"resultCount": total}},
        "context": {"searchToken": token},
    }}}


def test_search_returns_jobs_total_and_token():
    session = FakeSession(200, search_response([{"id": "1"}], 42))
    jobs, total, token = api.search(session, "junior developer", 1)
    assert (jobs, total, token) == ([{"id": "1"}], 42, "tok")
    assert session.payloads[0]["operationName"] == "JobSearchV7"


def test_cloudflare_challenge_is_a_jobstreet_error():
    session = FakeSession(403, "<!DOCTYPE html><title>Just a moment...</title>")
    with pytest.raises(api.JobStreetError, match="HTTP 403: <!DOCTYPE"):
        api.search(session, "x", 1)


def test_failed_fetch_is_a_jobstreet_error():
    with pytest.raises(api.JobStreetError, match="HTTP 0: AbortError"):
        api.search(FakeSession(0, "AbortError: signal is aborted"), "x", 1)


def test_graphql_errors_are_a_jobstreet_error():
    with pytest.raises(api.JobStreetError, match="GraphQL errors"):
        api.search(FakeSession(200, {"errors": [{"message": "bad"}]}), "x", 1)


def test_non_json_body_is_a_value_error():
    # scraper.collect() catches ValueError along with JobStreetError.
    with pytest.raises(ValueError):
        api.search(FakeSession(200, "not json"), "x", 1)


def test_job_details_returns_the_job():
    job = {"id": "7", "isLinkOut": False, "isExpired": False, "content": "<p>hi</p>"}
    session = FakeSession(200, {"data": {"jobDetails": {"job": job}}})
    assert api.job_details(session, 7) == job
    assert session.payloads[0]["variables"]["jobId"] == "7"


def test_fetch_leaves_browser_controlled_headers_to_the_browser():
    assert not {"user-agent", "origin", "referer", "accept-language"} & set(api.FETCH_HEADERS)
    assert api.FETCH_HEADERS["seek-request-country"] == "PH"
