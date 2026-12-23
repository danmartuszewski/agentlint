package clinic.store

import clinic.People
import java.sql.DriverManager
import kotlin.test.Test

class IntakeStoreTest {
    @Test
    fun `saves a form`() {
        DriverManager.getConnection(System.getenv("TEST_DATABASE_URL")).use {
            IntakeStore(it).save(People.ada)
        }
    }
}
