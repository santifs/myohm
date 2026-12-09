import Foundation
import Testing
@testable import BioMessAppFeature

@Suite("Body composition")
struct BodyCompositionTests {
    // Woman, 34 y, 168 cm, 61.6 kg, R50 580 Ω, Xc50 65 Ω (design example).
    let ana = BodyInputs(heightCm: 168, weightKg: 61.6, ageYears: 34, isMale: false, isAthlete: false, r50: 580, xc50: 65)

    @Test func lowFrequencySweepDoesNotReportAPhaseAt50KHz() {
        let sweep = SweepAnalysis(points: [
            SweepPoint(frequencyHz: 275.5, magnitude: 500, phaseAngle: 6),
            SweepPoint(frequencyHz: 1_850.25, magnitude: 490, phaseAngle: 3)
        ], repetitions: 1)
        #expect(sweep.atReference == nil)
    }

    @Test func genevaMatchesHandCalculation() throws {
        let e = try #require(BodyComposition.estimate(ana))
        #expect(e.equation == .geneva)
        #expect(abs(e.fatFreeMassKg - 43.79) < 0.01)
        #expect(abs(e.fatPercent - 28.9) < 0.05)
        #expect(abs((e.fatPercentError ?? 0) - 2.79) < 0.01)
    }

    @Test func selectsByPopulation() {
        var p = ana
        p.isAthlete = true
        #expect(BodyComposition.select(for: p) == .equation(.athletes))
        p.ageYears = 15
        #expect(BodyComposition.select(for: p) == .equation(.youth))
        p.ageYears = 8
        #expect(BodyComposition.select(for: p) == .tooYoung)
        var heavy = ana
        heavy.weightKg = 100
        #expect(BodyComposition.select(for: heavy) == .highBMI)
        #expect(BodyComposition.estimate(heavy) == nil)
    }

    /// The 28 Nov 2026 reading with a loose electrode (R 6513 Ω, Xc 140174 Ω) gave −25 959 % fat.
    @Test func rejectsReadingsOutsideTissue() {
        var bad = ana
        bad.r50 = 6513
        bad.xc50 = 140_174
        #expect(!WholeBodySignal.isPlausible(r50: bad.r50, xc50: bad.xc50))
        #expect(BodyComposition.estimate(bad) == nil)
        #expect(BodyComposition.checkedEstimate(bad, using: .geneva) == nil)
        #expect(WholeBodySignal.isPlausible(r50: ana.r50, xc50: ana.xc50))
    }

    @Test func manualEquationStillChecked() throws {
        // Any equation can be picked to compare; implausible results are withheld.
        let athletes = try #require(BodyComposition.checkedEstimate(ana, using: .athletes))
        #expect(athletes.equation == .athletes)
        var tiny = ana
        tiny.weightKg = 30
        #expect(BodyComposition.checkedEstimate(tiny, using: .athletes) == nil)
    }

    @Test func moisslWater() throws {
        let w = try #require(BodyWater.estimate(heightCm: 168, weightKg: 61.6, r0: 700, rInf: 470))
        #expect(abs(w.extracellularL - 13.8) < 0.05)
        #expect(abs(w.intracellularL - 19.9) < 0.05)
    }

    @Test func chamneyReferenceMan() {
        // Chamney 2007: a 73 kg reference man with 17.2 L ECW and 24.7 L ICW has 14.6 kg fat.
        let t = ChamneyTissues(water: BodyWater(extracellularL: 17.2, intracellularL: 24.7), weightKg: 73)
        #expect(abs(t.fatMassKg - 14.6) < 0.2)
        #expect(abs(t.excessFluidKg) < 1)
        #expect(!t.excessFluidIsUnusual)
    }

    @Test func spectrumMethodNeedsColeFit() throws {
        #expect(BodyComposition.estimate(ana, using: .spectroscopy) == nil)
        var withFit = ana
        withFit.r0 = 700
        withFit.rInf = 470
        let e = try #require(BodyComposition.checkedEstimate(withFit, using: .spectroscopy))
        #expect(abs(e.fatPercent - 23.9) < 0.2)
        #expect(e.tissues != nil)
        #expect(abs(e.fatFreeMassKg + e.fatMassKg - withFit.weightKg) < 1e-9)
    }

    @Test func sweepMedianAndReference() throws {
        func point(_ f: Float, _ r: Double, _ x: Double) -> ImpedanceData.MeasurementPoint {
            let mag = (r * r + x * x).squareRoot()
            return .init(frequency: f, magnitude: Float(mag), phase: Float(-atan2(x, r) * 180 / .pi))
        }
        let rep = [point(40_000, 590, 64), point(60_000, 570, 66)]
        let outlier = [point(40_000, 900, 10), point(60_000, 900, 10)]
        let data = ImpedanceData(repetitions: [rep, rep, outlier])
        let sweep = try #require(SweepAnalysis(data))
        let ref = try #require(sweep.atReference)
        #expect(abs(ref.resistance - 579.0) < 1)
        #expect(abs(ref.reactance - 65.1) < 0.5)
        #expect(ref.phaseAngle > 6 && ref.phaseAngle < 7)
    }
}

@Suite("Cole fit")
struct ColeFitTests {
    @Test func recoversSyntheticParameters() throws {
        let freqs = (0..<48).map { 4_000 * pow(198_000.0 / 4_000, Double($0) / 47) }
        let points = freqs.map { f -> SweepPoint in
            let m = ColeFit.model(f, r0: 700, rInf: 470, fc: 46_000, alpha: 0.72)
            return SweepPoint(frequencyHz: f, magnitude: (m.re * m.re + m.x * m.x).squareRoot(), phaseAngle: atan2(m.x, m.re) * 180 / .pi)
        }
        let fit = try #require(ColeFit.fit(SweepAnalysis(points: points, repetitions: 1)))
        #expect(abs(fit.r0 - 700) < 1)
        #expect(abs(fit.rInf - 470) < 1)
        #expect(abs(fit.fc - 46_000) / 46_000 < 0.01)
        #expect(abs(fit.alpha - 0.72) < 0.01)
    }
}

@Suite("Signal check")
struct SignalCheckTests {
    @Test func flagsNonTissuePhase() {
        let good = SweepAnalysis(points: (0..<48).map { SweepPoint(frequencyHz: 4_000 + Double($0) * 4_000, magnitude: 500, phaseAngle: 6) }, repetitions: 1)
        let bad = SweepAnalysis(points: (0..<48).map { SweepPoint(frequencyHz: 4_000 + Double($0) * 4_000, magnitude: 500, phaseAngle: 100) }, repetitions: 1)
        #expect(good.looksLikeTissue)
        #expect(!bad.looksLikeTissue)
    }
}
