import Foundation

@main struct CalendarMergeTests {
    static func main() throws {
        let base = try JSONDecoder().decode(Fields.self, from: Data(#"{"title":"Visit","address":"Demo","start":100,"end":200}"#.utf8))
        var local = base
        local.start += 10
        var remote = base
        remote.start += 20
        precondition(Reconciliation.decide(local: local, remote: base, base: base) == .push)
        precondition(Reconciliation.decide(local: base, remote: remote, base: base) == .pull)
        precondition(Reconciliation.decide(local: local, remote: remote, base: base) == .conflict)
        precondition(Reconciliation.decide(local: local, remote: local, base: nil) == .pull)
        print("Calendar reconciliation passed")
    }
}
