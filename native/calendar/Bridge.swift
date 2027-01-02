import EventKit
import Foundation

struct Fields: Codable, Equatable {
    var title: String
    var address: String
    var start: Int
    var end: Int

    init(_ event: EKEvent) {
        title = event.title ?? ""
        address = event.location ?? ""
        start = Int(event.startDate.timeIntervalSince1970)
        end = Int(event.endDate.timeIntervalSince1970)
    }

    func apply(to event: EKEvent) {
        event.title = title
        event.location = address
        event.startDate = Date(timeIntervalSince1970: Double(start))
        event.endDate = Date(timeIntervalSince1970: Double(end))
    }
}

struct Entry: Decodable {
    let id: String
    let marker: String
    let local: Fields
    let base: Fields?
    let nativeID: String?
    let externalID: String?
}
struct Request: Decodable {
    let action: String
    let calendar: String?
    let events: [Entry]?
    let google: Bool?
    let sourceID: String?
    let title: String?
}
struct ResultRow: Encodable {
    let id: String
    let nativeID: String?
    let value: Fields?
    let issue: String?
}
struct DiscoveredEvent: Encodable {
    let externalID: String
    let nativeID: String
    let value: Fields
}
struct Deletion: Encodable {
    let id: String
    let deleted: Bool
}
struct CalendarSource: Encodable {
    let id: String
    let title: String
}
struct CalendarChoice: Encodable {
    let id: String
    let title: String
    let source: String
    let calDAV: Bool
}
struct BridgeError: Error { let code: String; init(_ code: String) { self.code = code } }

enum Reconciliation {
    case pull, push, conflict

    static func decide(local: Fields, remote: Fields, base: Fields?) -> Self {
        if local == remote || local == base { return .pull }
        if remote == base { return .push }
        return .conflict
    }
}

#if !CALENDAR_TEST
@main
#endif
struct Bridge {
    static func emit<T: Encodable>(_ value: T) throws {
        FileHandle.standardOutput.write(try JSONEncoder().encode(value))
    }

    // Some CalDAV servers discard custom URL properties. Preserve the
    // per-appointment marker in the notes of app-created Google events too.
    static func marked(_ event: EKEvent, _ marker: URL) -> Bool {
        event.url == marker || event.notes?.components(separatedBy: .newlines).contains(marker.absoluteString) == true
    }

    static func findEvent(_ row: Entry, _ calendar: EKCalendar, _ store: EKEventStore) throws -> EKEvent? {
        let marker = URL(string: "contractor-manager://appointment/" + row.marker + "/" + row.id)!
        var match: EKEvent?
        if let id = row.nativeID, let event = store.event(withIdentifier: id),
           event.calendar.calendarIdentifier == calendar.calendarIdentifier {
            if let external = row.externalID {
                if event.calendarItemExternalIdentifier == external && event.url?.scheme != "contractor-manager" {
                    match = event
                }
            } else if marked(event, marker) {
                match = event
            } else {
                throw BridgeError("ambiguous")
            }
        }
        // A retry after a successful EventKit write may precede the SQLite commit.
        // Recover our own event by marker in the selected calendar only.
        if match == nil, let external = row.externalID {
            let candidates = store.calendarItems(withExternalIdentifier: external).compactMap { $0 as? EKEvent }
                .filter { $0.calendar.calendarIdentifier == calendar.calendarIdentifier && $0.url?.scheme != "contractor-manager" }
            if candidates.count > 1 { throw BridgeError("ambiguous") }
            match = candidates.first
        }
        if match == nil && row.externalID == nil {
            var matches = [String: EKEvent]()
            for timestamp in Set([row.local.start, row.base?.start ?? row.local.start]) {
                let date = Date(timeIntervalSince1970: Double(timestamp))
                let predicate = store.predicateForEvents(withStart: date.addingTimeInterval(-86400 * 180),
                    end: date.addingTimeInterval(86400 * 180), calendars: [calendar])
                for event in store.events(matching: predicate) where marked(event, marker) {
                    matches[event.calendarItemIdentifier] = event
                }
            }
            if matches.count > 1 { throw BridgeError("ambiguous") }
            match = matches.values.first
        }
        return match
    }

    static func reconcile(_ row: Entry, _ calendar: EKCalendar, _ store: EKEventStore, google: Bool = false) throws -> ResultRow {
        if let event = try findEvent(row, calendar, store) {
            if event.status == .canceled { throw BridgeError("missing") }
            if event.isAllDay || event.hasRecurrenceRules || event.hasAttendees {
                throw BridgeError("unsupported")
            }
            let remote = Fields(event)
            switch Reconciliation.decide(local: row.local, remote: remote, base: row.base) {
            case .pull:
                return ResultRow(id: row.id, nativeID: event.eventIdentifier, value: remote, issue: nil)
            case .conflict:
                return ResultRow(id: row.id, nativeID: event.eventIdentifier, value: remote, issue: "conflict")
            case .push:
                row.local.apply(to: event)
                try store.save(event, span: .thisEvent)
                return ResultRow(id: row.id, nativeID: event.eventIdentifier, value: Fields(event), issue: nil)
            }
        }
        if row.nativeID != nil || row.base != nil { throw BridgeError("missing") }
        let event = EKEvent(eventStore: store)
        event.calendar = calendar
        event.url = URL(string: "contractor-manager://appointment/" + row.marker + "/" + row.id)
        if google { event.notes = event.url?.absoluteString }
        row.local.apply(to: event)
        try store.save(event, span: .thisEvent)
        return ResultRow(id: row.id, nativeID: event.eventIdentifier, value: Fields(event), issue: nil)
    }

    static func main() async {
        do {
            let request = try JSONDecoder().decode(Request.self, from: FileHandle.standardInput.readDataToEndOfFile())
            if request.action == "version" { try emit(["version": "1"]); return }
            let store = EKEventStore()
            if ["authorize","sources"].contains(request.action) && EKEventStore.authorizationStatus(for: .event) == .notDetermined {
                guard try await store.requestFullAccessToEvents() else { throw BridgeError("permission") }
            }
            guard EKEventStore.authorizationStatus(for: .event) == .fullAccess else { throw BridgeError("permission") }
            let writable = store.calendars(for: .event).filter { $0.allowsContentModifications }
            if ["sources","create"].contains(request.action) {
                let sources = store.sources.filter { source in
                    source.sourceType == .calDAV || (request.google != true && source.sourceType == .local)
                }
                if request.action == "sources" {
                    try emit(sources.map { CalendarSource(id: $0.sourceIdentifier, title: $0.title) })
                    return
                }
                guard let source = sources.first(where: { $0.sourceIdentifier == request.sourceID }),
                      let title = request.title?.trimmingCharacters(in: .whitespacesAndNewlines),
                      !title.isEmpty, title.count <= 80 else { throw BridgeError("invalid") }
                if store.calendars(for: .event).contains(where: {
                    $0.source.sourceIdentifier == source.sourceIdentifier &&
                    $0.title.localizedCaseInsensitiveCompare(title) == .orderedSame
                }) { throw BridgeError("duplicate_calendar") }
                let created = EKCalendar(for: .event, eventStore: store)
                created.source = source
                created.title = title
                do { try store.saveCalendar(created, commit: true) }
                catch { throw BridgeError("create_failed") }
                try emit([CalendarChoice(id: created.calendarIdentifier, title: created.title,
                                         source: source.title, calDAV: source.sourceType == .calDAV)])
                return
            }
            if ["authorize","list"].contains(request.action) {
                try emit(writable.map { CalendarChoice(id: $0.calendarIdentifier, title: $0.title, source: $0.source.title, calDAV: $0.source.sourceType == .calDAV) })
                return
            }
            guard ["sync", "discover", "delete"].contains(request.action), let calendar = writable.first(where: { $0.calendarIdentifier == request.calendar })
            else { throw BridgeError("unavailable") }
            if request.google == true {
                guard calendar.source.sourceType == .calDAV
                else { throw BridgeError("unavailable") }
            }
            if request.action == "delete" {
                let results = (request.events ?? []).map { row -> Deletion in
                    do {
                        if let event = try findEvent(row, calendar, store) {
                            guard !event.isAllDay, !event.hasRecurrenceRules, !event.isDetached, !event.hasAttendees
                            else { throw BridgeError("unsupported") }
                            try store.remove(event, span: .thisEvent)
                        }
                        return Deletion(id: row.id, deleted: true)
                    } catch {
                        return Deletion(id: row.id, deleted: false)
                    }
                }
                try emit(results)
                return
            }
            if request.action == "discover" {
                let now = Date()
                let predicate = store.predicateForEvents(withStart: now.addingTimeInterval(-365 * 86400),
                    end: now.addingTimeInterval(730 * 86400), calendars: [calendar])
                let items = store.events(matching: predicate).compactMap { event -> DiscoveredEvent? in
                    guard !event.isAllDay, !event.hasRecurrenceRules, !event.isDetached, !event.hasAttendees,
                          event.status != .canceled, event.url?.scheme != "contractor-manager",
                          !(request.google == true && (event.notes ?? "").contains("contractor-manager://appointment/")),
                          let native = event.eventIdentifier, let external = event.calendarItemExternalIdentifier,
                          !external.isEmpty else { return nil }
                    return DiscoveredEvent(externalID: external, nativeID: native, value: Fields(event))
                }
                try emit(items)
                return
            }
            let results = (request.events ?? []).map { row -> ResultRow in
                do { return try reconcile(row, calendar, store, google: request.google == true) }
                catch { return ResultRow(id: row.id, nativeID: row.nativeID, value: nil,
                                         issue: (error as? BridgeError)?.code ?? "failed") }
            }
            try emit(results)
        } catch {
            try? emit(["error": (error as? BridgeError)?.code ?? "failed"])
        }
    }
}
