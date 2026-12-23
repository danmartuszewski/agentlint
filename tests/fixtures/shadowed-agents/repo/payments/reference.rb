module Reference
  MAX_LENGTH = 25

  def self.for(harbour_code, booking_id)
    "#{harbour_code}-#{booking_id}"[0, MAX_LENGTH]
  end
end
