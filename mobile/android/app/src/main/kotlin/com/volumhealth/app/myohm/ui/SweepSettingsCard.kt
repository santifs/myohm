package com.volumhealth.app.myohm.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.volumhealth.app.myohm.data.MyohmViewModel
import com.volumhealth.app.myohm.domain.SweepSettings

/** Advanced settings: the sweep used for every measurement with a person. */
@Composable
fun SweepSettingsCard(vm: MyohmViewModel) {
    val saved by vm.sweepSettings.collectAsState()
    var points by remember(saved) { mutableStateOf(saved.points.toString()) }
    var repetitions by remember(saved) { mutableStateOf(saved.repetitions.toString()) }
    var start by remember(saved) { mutableStateOf(kHzText(saved.startHz)) }
    var stop by remember(saved) { mutableStateOf(kHzText(saved.stopHz)) }

    val draft = SweepSettings(
        points = points.trim().toIntOrNull() ?: -1,
        repetitions = repetitions.trim().toIntOrNull() ?: -1,
        startHz = parseKHz(start) ?: -1.0,
        stopHz = parseKHz(stop) ?: -1.0
    )
    val problems = draft.problems
    val integer = KeyboardOptions(keyboardType = KeyboardType.Number)
    val decimal = KeyboardOptions(keyboardType = KeyboardType.Decimal)

    Column(Modifier.myohmCard(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            FormField(L("Start frequency"), Modifier.weight(1f)) { FieldInput(start, { start = it }, "4", decimal, "kHz") }
            FormField(L("Stop frequency"), Modifier.weight(1f)) { FieldInput(stop, { stop = it }, "198", decimal, "kHz") }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            FormField(L("Points per sweep"), Modifier.weight(1f)) { FieldInput(points, { points = it }, "48", integer) }
            FormField(L("Sweeps"), Modifier.weight(1f)) { FieldInput(repetitions, { repetitions = it }, "3", integer) }
        }
        problems.forEach { problem ->
            Text(problemText(problem), style = MyohmText.caption.copy(color = MyohmColor.accent))
        }
        if (draft.isValid && draft.startHz < SweepSettings.DEFAULT.startHz) {
            Text(L("Below 4 kHz, measurements may show more noise and error."), style = MyohmText.caption)
        }
        Text(
            if (draft.isValid && draft.repetitions > 1) L("The median of the %s sweeps at each frequency is kept.", draft.repetitions.toString())
            else L("Each frequency is measured once per sweep; with several sweeps the median is kept."),
            style = MyohmText.caption
        )
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            MyohmSecondaryButton(L("Restore defaults"), Modifier.weight(1f)) {
                vm.updateSweepSettings(SweepSettings.DEFAULT)
                points = SweepSettings.DEFAULT.points.toString()
                repetitions = SweepSettings.DEFAULT.repetitions.toString()
                start = kHzText(SweepSettings.DEFAULT.startHz)
                stop = kHzText(SweepSettings.DEFAULT.stopHz)
            }
            MyohmPrimaryButton(L("Save"), Modifier.weight(1f), enabled = draft.isValid && draft != saved) {
                vm.updateSweepSettings(draft)
            }
        }
    }
}

private fun problemText(problem: SweepSettings.Problem): String = when (problem) {
    SweepSettings.Problem.POINTS -> L("Points per sweep: between 2 and 100.")
    SweepSettings.Problem.REPETITIONS -> L("Sweeps: between 1 and 10.")
    SweepSettings.Problem.START -> L("Start frequency must be positive and below 198 kHz.")
    SweepSettings.Problem.STOP -> L("Stop frequency must be positive and at most 198 kHz.")
    SweepSettings.Problem.ORDER -> L("The start frequency must be lower than the stop frequency.")
}

private fun kHzText(hz: Double): String = (hz / 1000).toBigDecimal().stripTrailingZeros().toPlainString()

private fun parseKHz(text: String): Double? = text.trim().replace(',', '.').toDoubleOrNull()?.times(1000)
