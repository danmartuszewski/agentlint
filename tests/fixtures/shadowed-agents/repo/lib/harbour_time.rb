require "tzinfo"

module HarbourTime
  # Booking times have no zone in the database; the harbour decides it.
  def self.to_utc(local_time, zone_name)
    TZInfo::Timezone.get(zone_name).local_to_utc(local_time)
  end
end
