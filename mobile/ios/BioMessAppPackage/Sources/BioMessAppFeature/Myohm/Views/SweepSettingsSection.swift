import SwiftUI

/// Advanced settings: the sweep used for every measurement with a person.
struct SweepSettingsSection: View {
    @State private var saved = SweepSettings.load()
    @State private var points = ""
    @State private var repetitions = ""
    @State private var start = ""
    @State private var stop = ""
    @State private var loaded = false

    private var draft: SweepSettings {
        SweepSettings(
            points: Int(points.trimmingCharacters(in: .whitespaces)) ?? -1,
            repetitions: Int(repetitions.trimmingCharacters(in: .whitespaces)) ?? -1,
            startHz: Self.parseKHz(start) ?? -1,
            stopHz: Self.parseKHz(stop) ?? -1
        )
    }

    var body: some View {
        Section {
            field(L("Start frequency"), text: $start, unit: "kHz", keyboard: .decimalPad)
            field(L("Stop frequency"), text: $stop, unit: "kHz", keyboard: .decimalPad)
            field(L("Points per sweep"), text: $points, unit: nil, keyboard: .numberPad)
            field(L("Sweeps"), text: $repetitions, unit: nil, keyboard: .numberPad)
            ForEach(Array(draft.problems.enumerated()), id: \.offset) { _, problem in
                Text(Self.text(for: problem)).font(MyohmFont.caption).foregroundStyle(MyohmColor.accent)
            }
            if draft.isValid && draft.startHz < SweepSettings.default.startHz {
                Text(L("Below 4 kHz, measurements may show more noise and error.")).font(MyohmFont.caption)
            }
            Button(L("Save")) {
                draft.save()
                saved = draft
            }
            .disabled(!draft.isValid || draft == saved)
            Button(L("Restore defaults")) {
                SweepSettings.default.save()
                saved = .default
                fill(from: .default)
            }
        } header: {
            Text(L("Advanced · sweep"))
        } footer: {
            VStack(alignment: .leading, spacing: 6) {
                Text(draft.isValid && draft.repetitions > 1
                     ? L("The median of the \(String(draft.repetitions)) sweeps at each frequency is kept.")
                     : L("Each frequency is measured once per sweep; with several sweeps the median is kept."))
                Text(L("Used for every measurement with a person. Changing it makes new measurements harder to compare with earlier ones."))
            }
        }
        .onAppear {
            guard !loaded else { return }
            loaded = true
            fill(from: saved)
        }
    }

    private func field(_ label: String, text: Binding<String>, unit: String?, keyboard: UIKeyboardType) -> some View {
        HStack {
            Text(label)
            Spacer()
            TextField("", text: text)
                .keyboardType(keyboard)
                .multilineTextAlignment(.trailing)
                .frame(maxWidth: 90)
            if let unit { Text(unit).foregroundStyle(MyohmColor.muted) }
        }
    }

    private func fill(from settings: SweepSettings) {
        points = String(settings.points)
        repetitions = String(settings.repetitions)
        start = Self.kHzText(settings.startHz)
        stop = Self.kHzText(settings.stopHz)
    }

    private static func kHzText(_ hz: Double) -> String {
        let value = String(hz / 1000)
        return value.hasSuffix(".0") ? String(value.dropLast(2)) : value
    }

    private static func parseKHz(_ text: String) -> Double? {
        Double(text.trimmingCharacters(in: .whitespaces).replacingOccurrences(of: ",", with: ".")).map { $0 * 1000 }
    }

    private static func text(for problem: SweepSettings.Problem) -> String {
        switch problem {
        case .points: return L("Points per sweep: between 2 and 100.")
        case .repetitions: return L("Sweeps: between 1 and 10.")
        case .start: return L("Start frequency must be positive and below 198 kHz.")
        case .stop: return L("Stop frequency must be positive and at most 198 kHz.")
        case .order: return L("The start frequency must be lower than the stop frequency.")
        }
    }
}
