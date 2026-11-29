import SwiftUI
import Charts

/// Log frequency axis shared by the spectrum charts.
enum FrequencyAxis {
    static let ticks: [Double] = [1_000, 2_000, 5_000, 10_000, 20_000, 50_000, 100_000, 200_000]

    /// Range covering the frequencies with a small margin, defaulting to the standard sweep.
    static func domain(_ frequencies: [Double]) -> ClosedRange<Double> {
        let positive = frequencies.filter { $0 > 0 }
        let lo = positive.min() ?? 4_000
        let hi = positive.max() ?? 198_000
        return hi > lo ? (lo / 1.04)...(hi * 1.04) : (lo / 2)...(lo * 2)
    }

    static func ticks(in domain: ClosedRange<Double>) -> [Double] { ticks.filter(domain.contains) }
}

/// Bode diagram of the sweep in progress: the current sweep in full colour, earlier ones faint.
struct LiveBodeCard: View {
    let sweeps: [[ImpedanceData.MeasurementPoint]]
    let settings: SweepSettings
    let totalSweeps: Int

    private var domain: ClosedRange<Double> { FrequencyAxis.domain([settings.startHz, settings.stopHz]) }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(L("Bode · live")).font(MyohmFont.micro).foregroundStyle(MyohmColor.muted)
            Text(L("\(MyohmFormat.frequency(settings.startHz))–\(MyohmFormat.frequency(settings.stopHz)) · \(String(settings.points)) points per sweep"))
                .font(MyohmFont.caption).foregroundStyle(MyohmColor.muted)
            if (sweeps.last ?? []).isEmpty {
                Text(L("The curve will appear as frequencies arrive."))
                    .font(MyohmFont.caption).foregroundStyle(MyohmColor.muted)
                    .frame(maxWidth: .infinity, minHeight: 232)
            } else {
                Text("|Z| (Ω)").font(.system(size: 12, weight: .semibold)).foregroundStyle(MyohmColor.muted)
                chart { Double($0.magnitude) }
                Text("−φ (°)").font(.system(size: 12, weight: .semibold)).foregroundStyle(MyohmColor.muted)
                chart { abs(Double($0.phase)) }
            }
            Text(totalSweeps > 1
                 ? L("The median of the \(String(totalSweeps)) sweeps at each frequency will be kept.")
                 : L("A single sweep: no median."))
                .font(MyohmFont.caption).foregroundStyle(MyohmColor.muted)
        }
        .myohmCard()
    }

    private func chart(_ value: @escaping (ImpedanceData.MeasurementPoint) -> Double) -> some View {
        let last = sweeps.count - 1
        let values = sweeps.flatMap { $0.map(value) }
        let lo = values.min() ?? 0
        let hi = values.max() ?? 1
        let pad = max((hi - lo) * 0.08, 0.5)
        return Chart {
            ForEach(Array(sweeps.enumerated()), id: \.offset) { index, sweep in
                ForEach(Array(sweep.enumerated()), id: \.offset) { _, point in
                    LineMark(x: .value("Hz", Double(point.frequency)), y: .value("v", value(point)), series: .value("sweep", index))
                        .foregroundStyle(index == last ? MyohmColor.brand : MyohmColor.brand.opacity(0.22))
                        .lineStyle(StrokeStyle(lineWidth: index == last ? 2.5 : 1.5))
                        .interpolationMethod(.monotone)
                }
            }
        }
        .chartXScale(domain: domain, type: .log)
        .chartYScale(domain: (lo - pad)...(hi + pad))
        .chartXAxis {
            AxisMarks(values: FrequencyAxis.ticks(in: domain)) { value in
                AxisGridLine().foregroundStyle(MyohmColor.hairline)
                AxisValueLabel { Text(MyohmFormat.frequency(value.as(Double.self) ?? 0)) }
            }
        }
        .chartYAxis {
            AxisMarks(position: .leading, values: .automatic(desiredCount: 3)) { value in
                AxisGridLine().foregroundStyle(MyohmColor.hairline)
                AxisValueLabel { Text(value.as(Double.self).map { MyohmFormat.number($0, digits: 0) } ?? "") }
            }
        }
        .frame(height: 100)
    }
}
