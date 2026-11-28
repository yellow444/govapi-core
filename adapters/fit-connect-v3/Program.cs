using Fitko.FitConnect.Client.Client;
using Fitko.FitConnect.Client.Client.Roles;
using Fitko.FitConnect.Client.DependencyInjection;
using Fitko.FitConnect.Client.Models.Attachments;
using Fitko.FitConnect.Client.Models.Destinations;
using Fitko.FitConnect.Client.Models.EventLogs;
using Fitko.FitConnect.Client.Services.Submissions;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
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

    using var services = new ServiceCollection()
        .AddSingleton<IConfiguration>(new ConfigurationBuilder().AddInMemoryCollection(
            new Dictionary<string, string?>
            {
                ["FitConnect:EnvironmentTag"] = "TEST",
                ["FitConnect:Client:ClientId"] = Setting("CLIENT_ID"),
                ["FitConnect:Client:ClientSecret"] = Setting("CLIENT_SECRET"),
                ["FitConnect:Client:DestinationId"] = sender.ToString(),
            }).Build())
        .AddFitConnect(FitConnectRole.OnlineService)
        .BuildServiceProvider();
    var client = services.GetRequiredService<IOnlineServiceClient>();
    var input = await Console.In.ReadToEndAsync();

    if (args is ["send"])
    {
        var application = JsonSerializer.Deserialize<Application>(input, json);
        if (application?.Message is not { Length: >= 1 and <= 120 })
            throw new InvalidOperationException("Expected a synthetic application.");
        var draft = OutgoingSubmissionBuilder.Builder()
            .WithRecipient(Participant.Of(receiver, Addressing.ToService(service, "FIT-Connect Tutorial")))
            .WithJsonData(JsonSerializer.Serialize(application, json), new Uri(schema))
            .Build();
        var sent = await client.SendSubmission(draft);
        Console.WriteLine(JsonSerializer.Serialize(new
        {
            sent.CaseId, sent.SubmissionId, destinationId = receiver, submission = sent,
        }, json));
        return 0;
    }

    if (args is ["status"])
    {
        var receipt = JsonSerializer.Deserialize<Receipt>(input, json);
        if (receipt?.Submission is not { } submission || receipt.DestinationId != receiver
            || submission.DestinationId != receiver || submission.AuthenticationTags is null
            || receipt.CaseId == Guid.Empty || receipt.CaseId != submission.CaseId
            || receipt.SubmissionId == Guid.Empty || receipt.SubmissionId != submission.SubmissionId)
            throw new InvalidOperationException("Invalid TEST receipt.");
        var log = await client.GetSubmissionLog(submission);
        var events = log.Events.Where(item => item.CaseId == submission.CaseId
                && item.SubmissionId == submission.SubmissionId)
            .OrderBy(item => item.IssueTime)
            .Select(item => new { type = EventName(item.EventType.State), timestamp = item.IssueTime })
            .Where(item => item.type is not null);
        Console.WriteLine(JsonSerializer.Serialize(events, json));
        return 0;
    }
}
catch (Exception error)
{
    Console.Error.WriteLine($"FIT-Connect TEST v3 operation failed ({error.GetType().Name}).");
    return 1;
}

return 1;

static string? EventName(EventState state) => state switch
{
    EventState.Incomplete => "Create",
    EventState.Submitted => "Submit",
    EventState.Notified => "Notify",
    EventState.Forwarded => "Forward",
    EventState.Accepted => "Accept",
    EventState.Rejected => "Reject",
    EventState.Deleted => "Delete",
    _ => null,
};

record Application(string Message);
record Receipt(Guid CaseId, Guid SubmissionId, Guid DestinationId, SentSubmission? Submission);
