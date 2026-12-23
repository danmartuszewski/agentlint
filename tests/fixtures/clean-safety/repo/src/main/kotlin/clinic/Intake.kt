package clinic

import org.slf4j.LoggerFactory

data class Intake(val id: String, val name: String, val born: String, val insuranceNumber: String)

private val log = LoggerFactory.getLogger("intake")

fun receive(intake: Intake, save: (Intake) -> Unit) {
    save(intake)
    log.info("stored intake {}", intake.id)
}
