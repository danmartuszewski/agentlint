package clinic.consent

enum class Purpose { TREATMENT, INSURANCE, RESEARCH }

/** Research is off unless the patient turned it on. */
fun allowed(purpose: Purpose, given: Set<Purpose>): Boolean = purpose in given
