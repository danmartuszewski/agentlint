using System.IO.Ports;
using Meter.Import;
using Xunit;

namespace Meter.Tests;

public class ImportTests
{
    [Theory]
    [InlineData("firmware-1.csv")]
    [InlineData("firmware-2.csv")]
    [InlineData("firmware-3.csv")]
    public void ReadsEveryFirmwareVersion(string file)
    {
        Assert.All(CsvImporter.Read(Path.Combine("Samples", file)), r => Assert.True(r.IsOk));
    }

    [Fact]
    [Trait("Category", "Hardware")]
    public void ReadsFromSerialPort()
    {
        using var port = new SerialPort("/dev/ttyUSB0", 2400);
        port.Open();
        Assert.False(string.IsNullOrEmpty(port.ReadLine()));
    }
}
