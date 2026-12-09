package com.volumhealth.app.myohm

import com.volumhealth.app.myohm.domain.SweepSettings
import com.volumhealth.app.myohm.domain.SweepSettings.Problem
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SweepSettingsTest {
    @Test
    fun defaultsMatchTheStandardSweep() {
        val d = SweepSettings.DEFAULT
        assertEquals(listOf(48, 3), listOf(d.points, d.repetitions))
        assertEquals(4_000.0, d.startHz, 0.0)
        assertEquals(198_000.0, d.stopHz, 0.0)
        assertTrue(d.isValid)
    }

    @Test
    fun rejectsInvalidSweepValues() {
        assertEquals(listOf(Problem.POINTS), SweepSettings.DEFAULT.copy(points = 101).problems)
        assertEquals(listOf(Problem.REPETITIONS), SweepSettings.DEFAULT.copy(repetitions = 0).problems)
        assertEquals(listOf(Problem.START), SweepSettings.DEFAULT.copy(startHz = 0.0).problems)
        assertEquals(listOf(Problem.STOP), SweepSettings.DEFAULT.copy(stopHz = 200_000.0).problems)
        assertTrue(SweepSettings.DEFAULT.copy(startHz = 275.5, stopHz = 1_850.25).isValid)
        assertTrue(SweepSettings.DEFAULT.copy(startHz = 60_000.0).isValid)
    }
}
