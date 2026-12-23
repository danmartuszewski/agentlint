plugins {
    kotlin("jvm") version "2.2.20"
}

repositories { mavenCentral() }

dependencies {
    implementation("org.slf4j:slf4j-api:2.0.17")
    runtimeOnly("org.postgresql:postgresql:42.7.8")
    testImplementation(kotlin("test"))
}

fun run(vararg command: String) {
    val code = ProcessBuilder(*command).directory(projectDir).inheritIO().start().waitFor()
    check(code == 0) { "${command.first()} failed" }
}

val integration = sourceSets.create("integrationTest") {
    compileClasspath += sourceSets.main.get().output + sourceSets.test.get().output + configurations.testRuntimeClasspath.get()
    runtimeClasspath += output + compileClasspath
}

tasks.register<Test>("integrationTest") {
    description = "Tests the store against PostgreSQL in Docker."
    testClassesDirs = integration.output.classesDirs
    classpath = integration.runtimeClasspath
    environment("TEST_DATABASE_URL", "jdbc:postgresql://localhost:55432/intake?user=postgres")
    doFirst { run("docker", "compose", "up", "--detach", "--wait") }
    useJUnitPlatform()
}

tasks.register("purgeIntake") {
    description = "Deletes intake forms that are past their retention period."
    doLast {
        val ticket = providers.gradleProperty("ticket").orNull
        require(ticket != null) { "Pass -Pticket=<number>. Purging can't be undone." }
        run("scripts/purge.sh", ticket)
    }
}

tasks.test { useJUnitPlatform() }
