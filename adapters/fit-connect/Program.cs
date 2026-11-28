using FitConnect;
using FitConnect.Models;
using System.Text.Json;

const string service = "urn:de:fim:leika:leistung:99400048079000";
const string schema = "https://docs.fitko.de/fit-connect/sdk/lernen/fitconnect_demo_0.1.schema.json";
var json = new JsonSerializerOptions(JsonSerializerDefaults.Web);

static string Setting(string name) =>
    Environment.GetEnvironmentVariable("GOVAPI_FIT_" + name)
    ?? throw new InvalidOperationException("Missing FIT-Connect configuration.");

try
{
    var sender = Guid.Parse(Setting("SENDER_DESTINATION"));
    var receiver = Guid.Parse(Setting("RECEIVER_DESTINATION"));
    if (sender == Guid.Empty || receiver == Guid.Empty || sender == receiver)
        throw new InvalidOperationException("Separate TEST destinations are required.");

    var client = ClientFactory.CreateSenderClient(FitConnectEnvironment.Test,
        Setting("CLIENT_ID"), Setting("CLIENT_SECRET"));
    string input = await Console.In.ReadToEndAsync();

    if (args is ["send"])
    {
        var application = JsonSerializer.Deserialize<Application>(input, json);
        if (application?.Message is not { Length: >= 1 and <= 120 })
            throw new InvalidOperationException("Expected a synthetic application.");
        var draft = SendableSubmission.Builder()
            .SetDestination(receiver)
            .SetServiceType(service, "FIT-Connect Tutorial")
            .SetJsonData(JsonSerializer.Serialize(application, json), new Uri(schema))
            .SetMetadataVersion(new Version(2, 0, 0))
            .Build();
        var sent = await client.SendAsync(draft);
        var receipt = new Receipt(sent.CaseId, sent.SubmissionId, sent.DestinationId, sent.AuthenticationTags);
        Console.WriteLine(JsonSerializer.Serialize(receipt, json));
        return 0;
    }

    if (args is ["status"])
    {
        var receipt = JsonSerializer.Deserialize<Receipt>(input, json);
        if (receipt is null || receipt.CaseId == Guid.Empty || receipt.SubmissionId == Guid.Empty
            || receipt.DestinationId != receiver)
            throw new InvalidOperationException("Invalid TEST receipt.");
        var submission = new SentSubmission(receipt.SubmissionId, receipt.CaseId,
            receipt.DestinationId, receipt.Tags);
        var log = await client.GetEventLogForSubmissionAsync(submission);
        var events = log.Where(item => item.SubmissionId == receipt.SubmissionId)
            .OrderBy(item => item.EventTime)
            .Select(item => new { type = item.EventType.ToString(), timestamp = item.EventTime });
        Console.WriteLine(JsonSerializer.Serialize(events, json));
        return 0;
    }
}
catch (Exception)
{
    Console.Error.WriteLine("FIT-Connect TEST operation failed.");
    return 1;
}

return 1;

record Application(string Message);
record Receipt(Guid CaseId, Guid SubmissionId, Guid DestinationId, AuthenticationTags? Tags);
