package clinic.store

import clinic.Intake
import java.sql.Connection

class IntakeStore(private val connection: Connection) {
    fun save(intake: Intake) {
        connection.prepareStatement("INSERT INTO intake (id, name, born, insurance_number) VALUES (?, ?, ?, ?)").use {
            it.setString(1, intake.id)
            it.setString(2, intake.name)
            it.setString(3, intake.born)
            it.setString(4, intake.insuranceNumber)
            it.executeUpdate()
        }
    }
}
