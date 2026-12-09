"""
Thin client for the GraphQL endpoint the JobStreet PH website uses.

- search(): one page of search results (JobSearchV7, same query the site sends)
- job_details(): full description + whether applying goes to an external site

Requests go through a real Chromium (Playwright), not `requests`: JobStreet's
Cloudflare challenges every non-browser client (HTTP 403 "Just a moment...").
new_session() opens the site once so the browser passes that check, then each
query is a fetch() made from inside the page, same as the site's own calls.

The window is visible on purpose: Cloudflare also blocks headless Chromium, so
JobStreet runs on a PC with a logged-in user (run_jobstreet.bat, started by
Windows Task Scheduler; docs/JOBSTREET_LOCAL_SETUP.md), not on GitHub Actions.
"""

import atexit
import json
import logging
import uuid

SITE = "https://ph.jobstreet.com"
URL = f"{SITE}/graphql"

log = logging.getLogger(__name__)

# Work arrangement ids used by the site's "Remote options" filter.
WORK_ARRANGEMENT_REMOTE = "3"

SESSION_ID = str(uuid.uuid4())
VISITOR_ID = str(uuid.uuid4())

# Headers copied from a real browser request (minus login/cookies).
HEADERS = {
    "accept": "application/graphql-response+json,application/json;q=0.9",
    "accept-language": "en-US,en;q=0.9",
    "content-type": "application/json",
    "origin": "https://ph.jobstreet.com",
    "referer": "https://ph.jobstreet.com/",
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
    ),
    "seek-request-brand": "jobstreet",
    "seek-request-country": "PH",
    "x-seek-site": "chalice",
    "x-custom-features": "application/features.seek.all+json",
    "x-seek-ec-sessionid": SESSION_ID,
    "x-seek-ec-visitorid": VISITOR_ID,
}

# Exact query string the website sends (copied from the browser payload).
QUERY = "query JobSearchV7($params: JobSearchV7QueryInput!, $locale: Locale!, $zone: Zone!, $country: JobSearchV7Country!, $timezone: Timezone!, $tagsSubType: [JobSearchV7TagsSubType!]) {\n  jobSearchV7(params: $params) {\n    results {\n      jobs {\n        id\n        title\n        abstract\n        adDisplay\n        advertiser {\n          id\n          name\n          __typename\n        }\n        organisation {\n          id\n          name\n          companyProfileId\n          companyProfileUrl\n          companyProfileRelativeUrlToBeUsedWithZone\n          __typename\n        }\n        categories {\n          id\n          label(locale: $locale)\n          __typename\n        }\n        location {\n          id\n          countryCode\n          displayName {\n            text\n            __typename\n          }\n          seoHierarchy {\n            contextualName {\n              text\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        cjs {\n          workTypes {\n            sourceId\n            name(locale: $locale)\n            __typename\n          }\n          source {\n            isAutoIncluded\n            __typename\n          }\n          salary {\n            hideSalary\n            minimum\n            maximum\n            currency\n            period\n            displayValue\n            __typename\n          }\n          roleTitles {\n            shortId\n            isDistinct\n            __typename\n          }\n          product {\n            branding {\n              companyLogoURL\n              __typename\n            }\n            bullets\n            adType {\n              sourceId\n              __typename\n            }\n            __typename\n          }\n          externalReferences {\n            id\n            sourceSystem\n            type\n            metadata {\n              name\n              assets {\n                profilePhotoUrl\n                __typename\n              }\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        listedAt {\n          dateTimeUtc\n          label(context: JOB_POSTED, length: SHORT, timezone: $timezone, locale: $locale)\n          __typename\n        }\n        salary {\n          period\n          min\n          max\n          currency\n          __typename\n        }\n        sol\n        tags(subType: $tagsSubType) {\n          type\n          label(locale: $locale)\n          __typename\n        }\n        url\n        workArrangements {\n          id\n          label {\n            lang\n            text\n            __typename\n          }\n          __typename\n        }\n        activity {\n          visitedApplicationSite {\n            count\n            mostRecent {\n              dateTimeUtc\n              __typename\n            }\n            __typename\n          }\n          applicationEnds {\n            count\n            mostRecent {\n              dateTimeUtc\n              __typename\n            }\n            __typename\n          }\n          applicationStarts {\n            count\n            mostRecent {\n              dateTimeUtc\n              __typename\n            }\n            __typename\n          }\n          impressions {\n            count\n            mostRecent {\n              dateTimeUtc\n              __typename\n            }\n            __typename\n          }\n          jobDetails {\n            count\n            mostRecent {\n              dateTimeUtc\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        __typename\n      }\n      pagination {\n        page\n        pageSize\n        resultCount\n        __typename\n      }\n      __typename\n    }\n    enrichment {\n      facets {\n        categoryV1 {\n          id\n          label {\n            lang\n            text\n            __typename\n          }\n          count\n          __typename\n        }\n        distinctTitleV1 {\n          id\n          label\n          count\n          __typename\n        }\n        __typename\n      }\n      suggestions {\n        queryParamLabelsV1 {\n          text\n          where {\n            id\n            kind\n            label {\n              lang\n              text\n              __typename\n            }\n            contextualName {\n              lang\n              text\n              __typename\n            }\n            contextualNameLocalisations(siteKey: $country) {\n              lang\n              text\n              __typename\n            }\n            isGranular\n            defaultDistanceKms\n            __typename\n          }\n          locationsHierarchy {\n            id\n            kind\n            label {\n              lang\n              text\n              __typename\n            }\n            contextualName {\n              lang\n              text\n              __typename\n            }\n            isGranular\n            defaultDistanceKms\n            __typename\n          }\n          __typename\n        }\n        relatedSearchesV1 {\n          totalJobs\n          text\n          __typename\n        }\n        organisationV1 {\n          organisationId\n          organisationName\n          totalJobs\n          __typename\n        }\n        locationV1 {\n          local {\n            sequence\n            completions {\n              id\n              label(locale: $locale, zone: $zone, context: CONTEXTUAL_NAME, labelType: SHORT)\n              __typename\n            }\n            __typename\n          }\n          international {\n            sequence\n            completions {\n              id\n              label(locale: $locale, zone: $zone, context: CONTEXTUAL_NAME, labelType: SHORT)\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        sabFilterV1 {\n          showSABFilter\n          __typename\n        }\n        canonicalV1 {\n          text\n          where {\n            id\n            name\n            __typename\n          }\n          __typename\n        }\n        spellingCorrectionV1 {\n          type\n          count\n          searchToken\n          label {\n            lang\n            defaultText\n            __typename\n          }\n          intent {\n            country\n            locale\n            text\n            where\n            whereId\n            sort\n            distanceKms\n            filter {\n              advertiserId\n              categoryId\n              listedAt\n              organisationId\n              organisationName\n              salaryMin\n              salaryMax\n              tags\n              workTypeId\n              workArrangementId\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        __typename\n      }\n      __typename\n    }\n    context {\n      searchToken\n      filterNewSince\n      representations {\n        uiV1 {\n          country\n          locale\n          text\n          where\n          whereId\n          sort\n          distanceKms\n          filter {\n            advertiserId\n            categoryId\n            categoryName\n            listedAt\n            organisationId\n            organisationName\n            salaryMin\n            salaryMax\n            tags\n            workTypeId\n            workArrangementId\n            __typename\n          }\n          __typename\n        }\n        __typename\n      }\n      __typename\n    }\n    metadata {\n      flight\n      request {\n        correlationId\n        __typename\n      }\n      sol\n      __typename\n    }\n    __typename\n  }\n}"

DETAILS_QUERY = """query jobDetails($jobId: ID!, $sessionId: String!, $correlationId: String!) {
  jobDetails(id: $jobId, tracking: {channel: "WEB", jobDetailsViewedCorrelationId: $correlationId, sessionId: $sessionId}) {
    job {
      id
      isLinkOut
      isExpired
      content(platform: WEB)
    }
  }
}"""


class JobStreetError(Exception):
    pass


# The browser sets user-agent, origin, referer and accept-language itself (a page
# can't override them), so fetch() only gets the site-specific ones.
_BROWSER_SETS = {"user-agent", "origin", "referer", "accept-language"}
FETCH_HEADERS = {k: v for k, v in HEADERS.items() if k not in _BROWSER_SETS}

# Runs in the page. Never throws: a network error or timeout comes back as status 0.
_FETCH_JS = """async ({url, payload, headers, timeoutMs}) => {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const r = await fetch(url, {method: "POST", headers, body: JSON.stringify(payload),
                                signal: ctl.signal, credentials: "include"});
    return {status: r.status, text: await r.text()};
  } catch (e) {
    return {status: 0, text: String(e)};
  } finally {
    clearTimeout(timer);
  }
}"""

CHALLENGE_TITLE = "Just a moment"


class BrowserSession:
    """A visible Chromium window on the JobStreet site; post() sends one GraphQL query."""

    def __init__(self, timeout_s=30, challenge_wait_s=30):
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright

        self.timeout_s = timeout_s
        self._pw = sync_playwright().start()
        try:
            self._browser = self._pw.chromium.launch(headless=False)  # headless gets Cloudflare's 403
            self._page = self._browser.new_page(locale="en-US")
            self._page.goto(f"{SITE}/", wait_until="domcontentloaded", timeout=60_000)
            try:
                # Cloudflare's check finishes on its own and reloads the page.
                self._page.wait_for_function(
                    f"!document.title.includes({json.dumps(CHALLENGE_TITLE)})",
                    timeout=challenge_wait_s * 1000)
            except PlaywrightError:
                # Carry on: the searches then fail with the 403 and collect() reports it.
                log.warning("JobStreet still shows the Cloudflare check after %ds", challenge_wait_s)
        except Exception:
            self.close()
            raise

    def post(self, payload):
        """Returns (status, body text). Status 0: the request itself failed."""
        resp = self._page.evaluate(_FETCH_JS, {
            "url": URL, "payload": payload, "headers": FETCH_HEADERS,
            "timeoutMs": self.timeout_s * 1000,
        })
        return resp["status"], resp["text"]

    def close(self):
        """Safe to call more than once."""
        browser, self._browser = getattr(self, "_browser", None), None
        pw, self._pw = self._pw, None
        for shut in (browser and browser.close, pw and pw.stop):
            if shut:
                try:
                    shut()
                except Exception:  # already gone; nothing to clean up
                    pass


def new_session() -> BrowserSession:
    session = BrowserSession()
    # scraper.scrape() has no close step (requests sessions don't need one);
    # this shuts the browser down when the run ends.
    atexit.register(session.close)
    return session


def _post(session, payload):
    status, text = session.post(payload)
    if status != 200:
        raise JobStreetError(f"HTTP {status}: {text[:300]}")
    data = json.loads(text)
    if data.get("errors"):
        raise JobStreetError(f"GraphQL errors: {data['errors']}")
    return data["data"]


def search(session, keywords, page, location=None, distance_kms=50,
           remote_only=False, sort="listedAt", listed_within_days=None, search_token=None):
    """Returns (jobs, result_count, next_search_token)."""
    intent = {
        "country": "PH",
        "locale": "en-PH",
        "text": keywords,
        "sort": sort,
    }
    if location:
        intent["where"] = [location]
        intent["distanceKms"] = distance_kms
    search_filter = {}
    if remote_only:
        search_filter["workArrangementId"] = [WORK_ARRANGEMENT_REMOTE]
    if listed_within_days:
        search_filter["listedAt"] = f"{listed_within_days}d"   # site's "Listed in last X days"
    if search_filter:
        intent["filter"] = search_filter

    params = {
        "searchIntent": intent,
        "searchContext": {
            "brand": "jobstreet",
            "channel": "web",
            "solVisitorId": VISITOR_ID,
            "intent": "SEARCH",
            "source": "FE_SERP",
        },
        "responseConfig": {
            "results": ["jobs"],
            "representations": ["uiV1"],
            "page": page,
            "pageSize": 30,
            "enrichment": {
                "suggestions": [
                    "locationV1",
                    "queryParamLabelsV1",
                    "sabFilterV1",
                    "organisationV1",
                    "relatedSearchesV1",
                ],
                "relatedSearchesCount": 12,
            },
        },
        "sessionId": SESSION_ID,
    }
    if search_token:
        params["searchToken"] = search_token

    payload = {
        "operationName": "JobSearchV7",
        "variables": {
            "params": params,
            "locale": "en-PH",
            "zone": "asia-6",
            "timezone": "Asia/Manila",
            "country": "PH",
            "tagsSubType": ["VSAB"],
        },
        "extensions": {"clientLibrary": {"name": "@apollo/client", "version": "4.2.9"}},
        "query": QUERY,
    }

    result = _post(session, payload)["jobSearchV7"]
    token = (result.get("context") or {}).get("searchToken") or search_token
    results = result["results"]
    total = (results.get("pagination") or {}).get("resultCount") or 0
    return results.get("jobs") or [], total, token


def job_details(session, job_id):
    """Returns {"id", "isLinkOut", "isExpired", "content" (HTML)} or None."""
    payload = {
        "operationName": "jobDetails",
        "query": DETAILS_QUERY,
        "variables": {
            "jobId": str(job_id),
            "sessionId": SESSION_ID,
            "correlationId": str(uuid.uuid4()),
        },
    }
    return (_post(session, payload).get("jobDetails") or {}).get("job")
