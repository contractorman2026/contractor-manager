"""CalDAV transport for an owner's dedicated iCloud calendar."""
import base64
from datetime import datetime, timezone
import http.client
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as XML

from icalendar import Calendar, Event

from .calendar_sync import BridgeError, validate_fields

ROOT = "https://caldav.icloud.com/"
DAV = "{DAV:}"
CAL = "{urn:ietf:params:xml:ns:caldav}"
LIMIT = 16 * 1024 * 1024


def apple_url(base, href):
    url = urlsplit(urljoin(base, href))
    if (url.scheme != "https" or not re.fullmatch(r"(?:p[0-9]+-)?caldav\.icloud\.com", url.hostname or "")
            or url.username is not None or url.netloc not in (url.hostname, f"{url.hostname}:443")
            or url.query or url.fragment or any(c.isspace() for c in url.path)):
        raise BridgeError("unavailable")
    return "https://" + url.hostname + (url.path or "/")


def authorization(email, password):
    if (not isinstance(email, str) or len(email) > 254
            or not re.fullmatch(r"[^\s:@]+@[^\s:@]+", email)
            or not isinstance(password, str) or not re.fullmatch(r"(?:[a-zA-Z]{4}-){3}[a-zA-Z]{4}", password)):
        raise BridgeError("icloud_credentials")
    return "Basic " + base64.b64encode(f"{email}:{password}".encode()).decode()


class ICloudCalendar:
    def __init__(self, email, password):
        self.auth = authorization(email, password)
        self.resources = None

    def request(self, method, url, body=None, **headers):
        url = apple_url(ROOT, url)
        for _ in range(5):
            target = urlsplit(url)
            connection = http.client.HTTPSConnection(target.hostname, timeout=10)
            try:
                connection.request(method, target.path, body, {"Authorization": self.auth, **headers})
                response = connection.getresponse()
                status = response.status
                if status in (301, 302, 307, 308) and method == "PROPFIND":
                    location = response.getheader("Location")
                    if not location:
                        break
                    url = apple_url(url, location)
                    continue
                if status == 401:
                    raise BridgeError("icloud_credentials")
                if status == 412:
                    raise BridgeError("retry")
                content = response.read(LIMIT + 1)
                if len(content) > LIMIT:
                    raise BridgeError("unavailable")
                return status, url, content
            except (OSError, http.client.HTTPException, ValueError):
                raise BridgeError("unavailable") from None
            finally:
                connection.close()
        raise BridgeError("unavailable")

    def properties(self, method, url, body, depth):
        status, url, content = self.request(method, url, body, Depth=str(depth),
                                            **{"Content-Type": "application/xml; charset=utf-8"})
        if method == "REPORT" and status in (403, 404):
            raise BridgeError("icloud_calendar")
        if status != 207 or b"<!DOCTYPE" in content.upper():
            raise BridgeError("unavailable")
        try:
            root = XML.fromstring(content)
        except XML.ParseError:
            raise BridgeError("unavailable") from None
        if root.tag != DAV + "multistatus":
            raise BridgeError("unavailable")
        for response in root.findall(DAV + "response"):
            href = response.findtext(DAV + "href")
            if not href:
                continue
            props = {}
            for group in response.findall(DAV + "propstat"):
                prop_group = group.find(DAV + "prop")
                if prop_group is not None and (group.findtext(DAV + "status") or "").split()[1:2] == ["200"]:
                    props.update({prop.tag: prop for prop in prop_group})
            # Some iCloud REPORT responses use unpartitioned hrefs for resources.
            resolved = apple_url(url, href)
            if method == "REPORT" and urlsplit(resolved).hostname == "caldav.icloud.com":
                resolved = apple_url(url, urlsplit(resolved).path)
            yield resolved, props

    def propfind(self, url, depth, tags):
        return self.properties("PROPFIND", url,
            f'<d:propfind xmlns:d="DAV:" xmlns:c="{CAL[1:-1]}"><d:prop>{tags}</d:prop></d:propfind>', depth)

    def discover_url(self, url, tag, namespaces):
        for resolved, props in self.propfind(url, 0, tag):
            prop = props.get(namespaces)
            if prop is not None and (href := prop.findtext(DAV + "href")):
                return apple_url(resolved, href)
        raise BridgeError("unavailable")

    def calendars(self):
        principal = self.discover_url(ROOT, "<d:current-user-principal/>", DAV + "current-user-principal")
        home = self.discover_url(principal, "<c:calendar-home-set/>", CAL + "calendar-home-set")
        choices = []
        for url, props in self.propfind(home, 1, "<d:displayname/><d:resourcetype/><d:current-user-privilege-set/>"):
            kind = props.get(DAV + "resourcetype")
            privileges = props.get(DAV + "current-user-privilege-set")
            if kind is None or kind.find(CAL + "calendar") is None or privileges is None:
                continue
            names = {item.tag for privilege in privileges for item in privilege}
            if not names.intersection({DAV + "all", DAV + "write"}) and not {
                    DAV + "write-content", DAV + "bind", DAV + "unbind"}.issubset(names):
                continue
            title = props.get(DAV + "displayname")
            choices.append({"id": url.rstrip("/") + "/", "title": (title.text if title is not None else None) or "iCloud",
                            "source": "iCloud"})
        return choices

    def load(self, url):
        if self.resources is not None:
            return self.resources
        query = f'''<c:calendar-query xmlns:d="DAV:" xmlns:c="{CAL[1:-1]}">
          <d:prop><d:getetag/><c:calendar-data/></d:prop>
          <c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT"/></c:comp-filter></c:filter>
        </c:calendar-query>'''
        resources = {}
        for href, props in self.properties("REPORT", url, query, 1):
            if not href.startswith(url) or "/" in href[len(url):] or href == url:
                raise BridgeError("unavailable")
            ics = props.get(CAL + "calendar-data")
            etag = props.get(DAV + "getetag")
            if ics is None or not ics.text or etag is None or not re.fullmatch(r'"[^"\r\n]+"', etag.text or ""):
                raise BridgeError("unavailable")
            try:
                document = Calendar.from_ical(ics.text)
                events = document.walk("VEVENT")
                fields = None
                if len(events) == 1:
                    event = events[0]
                    if not any(name in event for name in (
                            "RRULE", "RDATE", "EXDATE", "EXRULE", "RECURRENCE-ID", "ATTENDEE", "ORGANIZER")):
                        start = event.decoded("DTSTART", None)
                        end = event.decoded("DTEND", None)
                        if all(isinstance(d, datetime) and d.utcoffset() is not None for d in (start, end)):
                            fields = dict(title=str(event.get("SUMMARY", "")), address=str(event.get("LOCATION", "")),
                                          start=int(start.timestamp()), end=int(end.timestamp()))
                            validate_fields(fields)
            except (ValueError, TypeError, OverflowError):
                fields = None
            resources[href] = (etag.text, document if fields is not None else None, fields)
        self.resources = resources
        return resources

    def apply(self, command):
        action = command["action"]
        url = command["calendar"]
        resources = self.load(url)
        if action == "discover":
            return [dict(nativeID=href, externalID=href, value=fields)
                    for href, (_, _, fields) in resources.items() if fields is not None]

        results = []
        for row in command["events"]:
            eid = row["id"]
            uid = f'{row["marker"]}-{eid}@contractor-manager'
            href = row["nativeID"] or url + uid + ".ics"
            if not href.startswith(url) or "/" in href[len(url):] or href == url:
                raise BridgeError("unavailable")
            etag, document, remote = resources.get(href, (None, None, None))
            if etag and not row["nativeID"] and (
                    document is None or str(document.walk("VEVENT")[0].get("UID")) != uid):
                raise BridgeError("unavailable")
            if action == "delete":
                if etag and remote is not None and (remote == row["base"] or remote == row["local"]):
                    status, _, _ = self.request("DELETE", href, **{"If-Match": etag})
                    if status not in (200, 204, 404):
                        raise BridgeError("unavailable")
                    resources.pop(href, None)
                    etag = None
                results.append(dict(id=eid, deleted=etag is None))
                continue
            if etag and remote is None:
                results.append(dict(id=eid, issue="unsupported"))
                continue
            if not etag and row["nativeID"]:
                results.append(dict(id=eid, issue="missing"))
                continue
            local, base = row["local"], row["base"]
            if remote is not None and local != remote and local != base and remote != base and base is not None:
                results.append(dict(id=eid, issue="conflict", value=remote, nativeID=href))
                continue
            if remote is not None and (local == base or local == remote):
                results.append(dict(id=eid, value=remote, nativeID=href))
                continue

            if document is None:
                document = Calendar()
                document.add("prodid", "-//Contractor Manager//Calendar//EN")
                document.add("version", "2.0")
                event = Event()
                event.add("uid", uid)
                document.add_component(event)
            else:
                event = document.walk("VEVENT")[0]
                event["SEQUENCE"] = int(event.get("SEQUENCE", 0)) + 1
            event.pop("DURATION", None)
            for key, value in dict(SUMMARY=local["title"], LOCATION=local["address"],
                                   DTSTART=datetime.fromtimestamp(local["start"], timezone.utc),
                                   DTEND=datetime.fromtimestamp(local["end"], timezone.utc),
                                   DTSTAMP=datetime.now(timezone.utc)).items():
                event.pop(key, None)
                event.add(key, value)
            condition = {"If-Match": etag} if etag else {"If-None-Match": "*"}
            status, _, _ = self.request("PUT", href, document.to_ical(),
                                        **{"Content-Type": "text/calendar; charset=utf-8", **condition})
            if status not in (200, 201, 204):
                raise BridgeError("unavailable")
            if not etag:
                # A deterministic URL makes retrying a create safe. Discovery
                # already receives this row's mapping from the sync result.
                resources.pop(href, None)
            results.append(dict(id=eid, value=local, nativeID=href))
        return results
