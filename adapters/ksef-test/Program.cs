using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Xml.Linq;
using KSeF.Client.Api.Builders.Auth;
using KSeF.Client.Api.Builders.Online;
using KSeF.Client.Api.Builders.X509Certificates;
using KSeF.Client.Api.Services;
using KSeF.Client.Api.Services.Internal;
using KSeF.Client.Clients;
using KSeF.Client.Core.Interfaces.Clients;
using KSeF.Client.Core.Interfaces.Services;
using KSeF.Client.Core.Models;
using KSeF.Client.Core.Models.Authorization;
using KSeF.Client.Core.Models.Authorization.Rev2;
using KSeF.Client.Core.Models.Invoices;
using KSeF.Client.Core.Models.Sessions;
using KSeF.Client.Core.Models.Sessions.OnlineSession;
using KSeF.Client.DI;
using KSeF.Client.Extensions;
using Microsoft.Extensions.DependencyInjection;

const string TestBaseUrl = "https://api-test.ksef.mf.gov.pl";
const string SummarySwitch = "--summary";

if (args.Length == 0 || (args[0] != "send" && args[0] != "read"))
{
    Console.Error.WriteLine("Usage: KsefTestCli send|read --summary <protected-path>");
    return 2;
}

string summaryPath = GetArg(args, SummarySwitch) ?? throw new ArgumentException("--summary is required.");
if (args[0] == "read")
{
    try
    {
        if (!File.Exists(summaryPath)) throw new InvalidDataException("No local KSeF TEST summary exists.");
        Console.WriteLine(JsonSerializer.Serialize(ReadSafeSummary(summaryPath)));
        return 0;
    }
    catch
    {
        Console.Error.WriteLine("The local KSeF TEST summary could not be read safely.");
        return 1;
    }
}

string stage = "local file reservation";
try
{
EnsureFreshExternalPath(summaryPath);
Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(summaryPath))!);
string upoPath = ReserveOperationFiles(summaryPath);
stage = "TEST certificate configuration";
CryptographyConfigInitializer.EnsureInitialized();
var services = new ServiceCollection();
services.AddKSeFClient(options =>
{
    options.BaseUrl = TestBaseUrl;
    options.UseCamelCaseForRequests = false;
});
services.AddSingleton<ICryptographyClient, CryptographyClient>();
services.AddSingleton<ICertificateFetcher, DefaultCertificateFetcher>();
services.AddSingleton<ICryptographyService, CryptographyService>();
services.AddSingleton<CryptographyWarmupHostedService>();
using var provider = services.BuildServiceProvider(new ServiceProviderOptions { ValidateOnBuild = true, ValidateScopes = true });
await provider.GetRequiredService<CryptographyWarmupHostedService>().StartAsync(CancellationToken.None);
using var scope = provider.CreateScope();
var scoped = scope.ServiceProvider;

var authorization = scoped.GetRequiredService<IAuthorizationClient>();
var ksef = scoped.GetRequiredService<IKSeFClient>();
var crypto = scoped.GetRequiredService<ICryptographyService>();
string nip = RandomNip();
stage = "TEST authentication";
var auth = await AuthenticateAsync(authorization, nip);
var encryption = crypto.GetEncryptionData();
var openRequest = OpenOnlineSessionRequestBuilder.Create()
    .WithFormCode(SystemCodeHelper.GetSystemCode(SystemCode.FA3), "1-0E", "FA")
    .WithEncryption(encryption.EncryptionInfo.EncryptedSymmetricKey, encryption.EncryptionInfo.InitializationVector, encryption.EncryptionInfo.PublicKeyId)
    .Build();
stage = "open TEST session";
var opened = await ksef.OpenOnlineSessionAsync(openRequest, auth.AccessToken.Token, cancellationToken: CancellationToken.None);
string invoiceXml = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "invoice-fa3.xml"), Encoding.UTF8)
    .Replace("#nip#", nip, StringComparison.Ordinal)
    .Replace("#buyer_nip#", RandomNip(), StringComparison.Ordinal)
    .Replace("#buyer_customer#", RandomCustomerNumber(), StringComparison.Ordinal)
    .Replace("#seller_name#", "GovAPI TEST Seller " + Guid.NewGuid().ToString("N")[..8], StringComparison.Ordinal)
    .Replace("#buyer_name#", "GovAPI TEST Buyer " + Guid.NewGuid().ToString("N")[..8], StringComparison.Ordinal)
    .Replace("#seller_address#", "Fictional TEST Street 1", StringComparison.Ordinal)
    .Replace("#buyer_address#", "Fictional TEST Street 2", StringComparison.Ordinal)
    .Replace("#invoice_number#", Guid.NewGuid().ToString("N"), StringComparison.Ordinal);
byte[] invoice = Encoding.UTF8.GetBytes(invoiceXml);
byte[] encrypted = crypto.EncryptBytesWithAES256(invoice, encryption.CipherKey, encryption.CipherIv);
FileMetadata invoiceMetadata = crypto.GetMetaData(invoice);
FileMetadata encryptedMetadata = crypto.GetMetaData(encrypted);
var sendRequest = SendInvoiceOnlineSessionRequestBuilder.Create()
    .WithInvoiceHash(invoiceMetadata.HashSHA, invoiceMetadata.FileSize)
    .WithEncryptedDocumentHash(encryptedMetadata.HashSHA, encryptedMetadata.FileSize)
    .WithEncryptedDocumentContent(Convert.ToBase64String(encrypted))
    .Build();
stage = "invoice submission";
var sent = await ksef.SendOnlineSessionInvoiceAsync(sendRequest, opened.ReferenceNumber, auth.AccessToken.Token);
stage = "session processing";
var status = await PollAsync(() => ksef.GetSessionStatusAsync(opened.ReferenceNumber, auth.AccessToken.Token), s => s.SuccessfulInvoiceCount is not null);
await ksef.CloseOnlineSessionAsync(opened.ReferenceNumber, auth.AccessToken.Token);
var closed = await PollAsync(() => ksef.GetSessionStatusAsync(opened.ReferenceNumber, auth.AccessToken.Token),
    s => s.Status is not null && s.Status.Code == 200 && s.SuccessfulInvoiceCount == 1);
var invoices = await PollAsync(() => ksef.GetSessionInvoicesAsync(opened.ReferenceNumber, auth.AccessToken.Token),
    result => result.Invoices.Count == 1 && result.Invoices.Single().Status is not null &&
              result.Invoices.Single().Status.Code == 200 &&
              StringComparer.Ordinal.Equals(result.Invoices.Single().InvoiceHash, invoiceMetadata.HashSHA));
var listedInvoice = invoices.Invoices.Single();
stage = "invoice receipt retrieval";
string upoXml = await ksef.GetSessionInvoiceUpoByReferenceNumberAsync(opened.ReferenceNumber, sent.ReferenceNumber, auth.AccessToken.Token);
bool upoParsed = !string.IsNullOrWhiteSpace(upoXml) && upoXml.Contains("UPO", StringComparison.OrdinalIgnoreCase);
var upo = XDocument.Parse(upoXml);
string? upoInvoiceHash = upo.Descendants().FirstOrDefault(e => e.Name.LocalName == "SkrotDokumentu")?.Value.Trim();
string? upoSessionReference = upo.Descendants().FirstOrDefault(e => e.Name.LocalName == "NumerReferencyjnySesji")?.Value.Trim();
string? upoKsefNumber = upo.Descendants().FirstOrDefault(e => e.Name.LocalName == "NumerKSeFDokumentu")?.Value.Trim();
string? listedKsefNumber = listedInvoice.KsefNumber;
bool correlationVerified = upoParsed &&
    StringComparer.Ordinal.Equals(upoInvoiceHash, invoiceMetadata.HashSHA) &&
    StringComparer.Ordinal.Equals(upoSessionReference, opened.ReferenceNumber) &&
    !string.IsNullOrWhiteSpace(upoKsefNumber) &&
    StringComparer.Ordinal.Equals(listedKsefNumber, upoKsefNumber);
WriteReservedText(upoPath, upoXml);
var summary = new
{
    environment = "TEST",
    host = TestBaseUrl,
    form = "FA(3)",
    authenticated = true,
    submitted = !string.IsNullOrWhiteSpace(sent.ReferenceNumber),
    post_send_status_observed = status.SuccessfulInvoiceCount == 1,
    session_closed = closed.Status.Code == 200 && closed.SuccessfulInvoiceCount == 1,
    invoice_listed = invoices.Invoices.Count == 1 && listedInvoice.Status.Code == 200,
    upo_retrieved = upoParsed,
    raw_upo_saved = true,
    correlation_verified = correlationVerified,
    acknowledged = correlationVerified,
    completed_utc = DateTimeOffset.UtcNow,
    identifiers_redacted = true
};
WriteReservedText(summaryPath, JsonSerializer.Serialize(summary, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine(JsonSerializer.Serialize(summary));
return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine($"KSeF TEST stopped during {stage} ({error.GetType().Name}).");
    return 1;
}

static string? GetArg(string[] args, string name)
{
    int index = Array.IndexOf(args, name);
    return index >= 0 && index + 1 < args.Length ? args[index + 1] : null;
}

static string RandomNip()
{
    int[] weights = { 6, 5, 7, 2, 3, 4, 5, 6, 7 };
    while (true)
    {
        int[] digits = Enumerable.Range(0, 9).Select(index =>
            index == 0 ? RandomNumberGenerator.GetInt32(1, 10) : RandomNumberGenerator.GetInt32(0, 10)).ToArray();
        int check = weights.Zip(digits).Sum(pair => pair.First * pair.Second) % 11;
        if (check != 10) return string.Concat(digits) + check;
    }
}

static string RandomCustomerNumber()
{
    return RandomNumberGenerator.GetInt32(10000000, 100000000).ToString();
}

static object ReadSafeSummary(string path)
{
    using JsonDocument document = JsonDocument.Parse(File.ReadAllText(path, Encoding.UTF8));
    JsonElement root = document.RootElement;
    string environment = RequiredString(root, "environment");
    string host = RequiredString(root, "host");
    string form = RequiredString(root, "form");
    if (environment != "TEST" || host != TestBaseUrl || form != "FA(3)" ||
        !root.TryGetProperty("identifiers_redacted", out JsonElement redacted) || !redacted.GetBoolean())
        throw new InvalidDataException("The local summary is not a redacted KSeF TEST summary.");
    return new
    {
        environment = "TEST", host = TestBaseUrl, form = "FA(3)",
        authenticated = ReadBool(root, "authenticated"), submitted = ReadBool(root, "submitted"),
        post_send_status_observed = ReadBool(root, "post_send_status_observed"),
        session_closed = ReadBool(root, "session_closed"), invoice_listed = ReadBool(root, "invoice_listed"),
        upo_retrieved = ReadBool(root, "upo_retrieved"), raw_upo_saved = ReadBool(root, "raw_upo_saved"),
        correlation_verified = ReadBool(root, "correlation_verified"), acknowledged = ReadBool(root, "acknowledged"),
        completed_utc = DateTimeOffset.Parse(RequiredString(root, "completed_utc"),
            System.Globalization.CultureInfo.InvariantCulture).ToUniversalTime(), identifiers_redacted = true
    };
}

static string RequiredString(JsonElement root, string name) =>
    root.TryGetProperty(name, out JsonElement value) && value.ValueKind == JsonValueKind.String
        ? value.GetString()! : throw new InvalidDataException($"The local summary has no valid {name}.");

static bool ReadBool(JsonElement root, string name) =>
    root.TryGetProperty(name, out JsonElement value) && value.ValueKind == JsonValueKind.True && value.GetBoolean();

static void EnsureFreshExternalPath(string summaryPath)
{
    string full = Path.GetFullPath(summaryPath);
    string? checkout = FindCheckoutRoot();
    if (checkout is not null && full.StartsWith(checkout + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
        throw new InvalidOperationException("Send requires a protected summary path outside the Core checkout.");
    if (File.Exists(full) || File.Exists(Path.Combine(Path.GetDirectoryName(full)!, "upo-latest.xml")))
        throw new IOException("Refusing to overwrite an existing KSeF TEST summary or UPO.");
}

static string ReserveOperationFiles(string summaryPath)
{
    string fullSummary = Path.GetFullPath(summaryPath);
    string upoPath = Path.Combine(Path.GetDirectoryName(fullSummary)!, "upo-latest.xml");
    using (new FileStream(fullSummary, FileMode.CreateNew, FileAccess.Write, FileShare.None)) { }
    try
    {
        using (new FileStream(upoPath, FileMode.CreateNew, FileAccess.Write, FileShare.None)) { }
    }
    catch
    {
        File.Delete(fullSummary);
        throw;
    }
    return upoPath;
}

static void WriteReservedText(string path, string content)
{
    using FileStream stream = new(path, FileMode.Open, FileAccess.Write, FileShare.Read);
    stream.SetLength(0);
    using StreamWriter writer = new(stream, new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
    writer.Write(content);
}

static string? FindCheckoutRoot()
{
    DirectoryInfo? current = new(AppContext.BaseDirectory);
    while (current is not null)
    {
        if (current.Name.Equals("ksef-test", StringComparison.OrdinalIgnoreCase) &&
            current.Parent?.Name.Equals("adapters", StringComparison.OrdinalIgnoreCase) == true)
            return current.Parent.Parent?.FullName;
        current = current.Parent;
    }
    return null;
}

static async Task<AuthenticationOperationStatusResponse> AuthenticateAsync(IAuthorizationClient client, string nip)
{
    var challenge = await client.GetAuthChallengeAsync();
    using X509Certificate2 certificate = SelfSignedCertificateForSignatureBuilder.Create()
        .WithGivenName("A").WithSurname("R").WithSerialNumber("TINPL-" + nip).WithCommonName("A R").AndEncryptionType(EncryptionMethodEnum.Rsa).Build();
    var request = AuthTokenRequestBuilder.Create().WithChallenge(challenge.Challenge)
        .WithContext(AuthenticationTokenContextIdentifierType.Nip, nip)
        .WithIdentifierType(AuthenticationTokenSubjectIdentifierTypeEnum.CertificateSubject).Build();
    string signed = SignatureService.Sign(AuthenticationTokenRequestSerializer.SerializeToXmlString(request), certificate);
    var operation = await client.SubmitXadesAuthRequestAsync(signed, false, true, CancellationToken.None);
    AuthStatusRev2 authStatus = await PollAsync(() => client.GetAuthStatusRev2Async(operation.ReferenceNumber, operation.AuthenticationToken.Token), s => s.Status.Code != 100);
    if (authStatus.Status.Code != 200) throw new InvalidOperationException("KSeF TEST authentication did not succeed.");
    return await client.GetAccessTokenAsync(operation.AuthenticationToken.Token);
}

static async Task<T> PollAsync<T>(Func<Task<T>> action, Func<T, bool> done)
{
    for (int i = 0; i < 60; i++)
    {
        T value = await action();
        if (done(value)) return value;
        await Task.Delay(1000);
    }
    throw new TimeoutException("KSeF TEST operation did not reach a terminal state.");
}
