import Foundation

/// Sweep used for every measurement with a person. The firmware accepts 2–100 points,
/// 1–10 repetitions and a stop frequency up to 198 kHz. The range must include 50 kHz,
/// because the phase angle and the whole-body equations are read there.
public struct SweepSettings: Equatable, Sendable {
    public var points: Int
    public var repetitions: Int
    public var startHz: Double
    public var stopHz: Double

    public enum Problem: Sendable { case points, repetitions, start, stop, order }

    public static let `default` = SweepSettings(points: 48, repetitions: 3, startHz: 4_000, stopHz: 198_000)
    public static let pointsRange = 2...100
    public static let repetitionsRange = 1...10
    public static let startRange = 1_000.0...50_000.0
    public static let stopRange = 50_000.0...198_000.0

    public init(points: Int, repetitions: Int, startHz: Double, stopHz: Double) {
        self.points = points
        self.repetitions = repetitions
        self.startHz = startHz
        self.stopHz = stopHz
    }

    public var problems: [Problem] {
        var list: [Problem] = []
        if !Self.pointsRange.contains(points) { list.append(.points) }
        if !Self.repetitionsRange.contains(repetitions) { list.append(.repetitions) }
        if !Self.startRange.contains(startHz) { list.append(.start) }
        if !Self.stopRange.contains(stopHz) { list.append(.stop) }
        if startHz >= stopHz { list.append(.order) }
        return list
    }

    public var isValid: Bool { problems.isEmpty }

    private enum Key {
        static let points = "sweepPoints"
        static let repetitions = "sweepRepetitions"
        static let start = "sweepStartHz"
        static let stop = "sweepStopHz"
    }

    /// Stored settings, or the defaults when nothing valid is stored.
    public static func load(_ defaults: UserDefaults = .standard) -> SweepSettings {
        guard defaults.object(forKey: Key.points) != nil else { return .default }
        let stored = SweepSettings(
            points: defaults.integer(forKey: Key.points),
            repetitions: defaults.integer(forKey: Key.repetitions),
            startHz: defaults.double(forKey: Key.start),
            stopHz: defaults.double(forKey: Key.stop)
        )
        return stored.isValid ? stored : .default
    }

    public func save(_ defaults: UserDefaults = .standard) {
        guard isValid else { return }
        defaults.set(points, forKey: Key.points)
        defaults.set(repetitions, forKey: Key.repetitions)
        defaults.set(startHz, forKey: Key.start)
        defaults.set(stopHz, forKey: Key.stop)
    }
}
