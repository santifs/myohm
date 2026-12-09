package com.volumhealth.app.myohm.domain

import android.content.SharedPreferences

/**
 * Sweep used for every measurement with a person. The firmware accepts 2–100 points,
 * 1–10 repetitions and positive, ordered frequencies up to 198 kHz.
 */
data class SweepSettings(
    val points: Int = DEFAULT.points,
    val repetitions: Int = DEFAULT.repetitions,
    val startHz: Double = DEFAULT.startHz,
    val stopHz: Double = DEFAULT.stopHz
) {
    enum class Problem { POINTS, REPETITIONS, START, STOP, ORDER }

    val problems: List<Problem>
        get() = buildList {
            if (points !in POINTS) add(Problem.POINTS)
            if (repetitions !in REPETITIONS) add(Problem.REPETITIONS)
            if (!startHz.isFinite() || startHz.toFloat() <= 0f || startHz >= MAX_HZ) add(Problem.START)
            if (!stopHz.isFinite() || stopHz.toFloat() <= 0f || stopHz > MAX_HZ) add(Problem.STOP)
            if (startHz.toFloat() >= stopHz.toFloat()) add(Problem.ORDER)
        }

    val isValid: Boolean get() = problems.isEmpty()
    val isDefault: Boolean get() = this == DEFAULT

    fun save(prefs: SharedPreferences) {
        prefs.edit()
            .putInt(KEY_POINTS, points)
            .putInt(KEY_REPETITIONS, repetitions)
            .putFloat(KEY_START, startHz.toFloat())
            .putFloat(KEY_STOP, stopHz.toFloat())
            .apply()
    }

    companion object {
        val DEFAULT = SweepSettings(points = 48, repetitions = 3, startHz = 4_000.0, stopHz = 198_000.0)
        val POINTS = 2..100
        val REPETITIONS = 1..10
        const val MAX_HZ = 198_000.0

        private const val KEY_POINTS = "sweepPoints"
        private const val KEY_REPETITIONS = "sweepRepetitions"
        private const val KEY_START = "sweepStartHz"
        private const val KEY_STOP = "sweepStopHz"

        /** Stored settings, or the defaults when nothing valid is stored. */
        fun load(prefs: SharedPreferences): SweepSettings {
            val stored = SweepSettings(
                points = prefs.getInt(KEY_POINTS, DEFAULT.points),
                repetitions = prefs.getInt(KEY_REPETITIONS, DEFAULT.repetitions),
                startHz = prefs.getFloat(KEY_START, DEFAULT.startHz.toFloat()).toDouble(),
                stopHz = prefs.getFloat(KEY_STOP, DEFAULT.stopHz.toFloat()).toDouble()
            )
            return if (stored.isValid) stored else DEFAULT
        }
    }
}
