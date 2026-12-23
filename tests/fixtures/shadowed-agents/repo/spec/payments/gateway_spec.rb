require_relative "../../payments/gateway"
require_relative "../../payments/reference"

RSpec.describe Gateway do
  it "charges through the gateway in use" do
    reference = Reference.for("KVH", 42)
    expect(Gateway.current.charge(reference, 25_000)[:status]).to eq("paid")
  end
end
