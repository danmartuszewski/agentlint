require_relative "../lib/harbour_time"

RSpec.describe HarbourTime do
  it "uses the harbour's own zone" do
    local = Time.utc(2026, 7, 1, 12, 0)
    expect(HarbourTime.to_utc(local, ZONES["KVH"]).hour).to eq(10)
  end
end
