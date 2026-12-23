using System.Globalization;
using System.Text;
using Meter.Domain;

namespace Meter.Import;

public static class CsvImporter
{
    public static IEnumerable<Result<Reading>> Read(string path)
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
        var row = 0;
        foreach (var line in File.ReadLines(path, Encoding.GetEncoding(1252)))
        {
            row++;
            var cells = line.Split(';');
            if (cells.Length != 3
                || !DateTime.TryParseExact(cells[1], "yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture, DateTimeStyles.None, out var at)
                || !decimal.TryParse(cells[2], CultureInfo.InvariantCulture, out var value))
            {
                yield return Result<Reading>.Fail($"row {row}: unreadable");
                continue;
            }
            yield return Reading.Create(cells[0], MeterClock.ToUtc(at), value);
        }
    }
}
