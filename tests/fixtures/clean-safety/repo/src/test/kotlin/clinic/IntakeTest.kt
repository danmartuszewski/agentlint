package clinic

import clinic.consent.Purpose
import clinic.consent.allowed
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse

class IntakeTest {
    @Test
    fun `a received form is stored`() {
        val stored = mutableListOf<Intake>()
        receive(People.ada, stored::add)
        assertEquals(listOf(People.ada), stored)
    }

    @Test
    fun `research needs consent`() {
        assertFalse(allowed(Purpose.RESEARCH, setOf(Purpose.TREATMENT)))
    }
}
