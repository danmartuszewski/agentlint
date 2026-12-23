module Gateway
  class Fake
    def charge(_reference, amount) = { status: "paid", amount: amount }
  end

  class Bank
    def charge(_reference, _amount) = raise(NotImplementedError, "set up in deployment")
  end

  def self.current
    ENV["PAYMENTS_GATEWAY"] == "fake" ? Fake.new : Bank.new
  end
end
