using System;
using System.Globalization;
using System.Runtime.Serialization;
using System.Security.Cryptography.X509Certificates;
using System.ServiceModel;
using System.Text.RegularExpressions;

internal static class Contract
{
    public const string Service = "https://edelivery.egov.bg/services/integration";
    public const string Data = "http://schemas.datacontract.org/2004/07/EDelivery.Common.DataContracts";
    public const string Subject = Data + ".ESubject";
    public const string Enums = "http://schemas.datacontract.org/2004/07/EDelivery.Common.Enums";
    public const string Text = "Synthetic GovAPI TEST message for the controlled recipient institution.";
}

[ServiceContract(Name = "IEDeliveryIntegrationService", Namespace = Contract.Service)]
public interface ISentDelivery
{
    [OperationContract(Action = Contract.Service + "/IEDeliveryIntegrationService/GetSubjectInfo",
        ReplyAction = Contract.Service + "/IEDeliveryIntegrationService/GetSubjectInfoResponse")]
    DcSubjectInfo GetSubjectInfo(Guid electronicSubjectId, string operatorEGN);

    [OperationContract(Action = Contract.Service + "/IEDeliveryIntegrationService/SendMessage",
        ReplyAction = Contract.Service + "/IEDeliveryIntegrationService/SendMessageResponse")]
    int SendMessage(DcMessageDetails message, ProfileType receiverType, string receiverUniqueIdentifier,
        string receiverPhone, string receiverEmail, string serviceOID, string operatorEGN);

    [OperationContract(Action = Contract.Service + "/IEDeliveryIntegrationService/GetSentMessageStatus",
        ReplyAction = Contract.Service + "/IEDeliveryIntegrationService/GetSentMessageStatusResponse")]
    DcMessageDetails GetSentMessageStatus(int messageId, string operatorEGN);
}

[DataContract(Name = "eProfileType", Namespace = Contract.Enums)]
public enum ProfileType
{
    [EnumMember] Person, [EnumMember] LegalPerson, [EnumMember] Institution, [EnumMember] Administrator
}

[DataContract(Name = "DcSubjectPublicInfo", Namespace = Contract.Subject)]
public class DcSubjectPublicInfo
{
    [DataMember] public Guid ElectronicSubjectId { get; set; }
    [DataMember] public bool IsActivated { get; set; }
    [DataMember] public ProfileType ProfileType { get; set; }
}

[DataContract(Name = "DcSubjectInfo", Namespace = Contract.Subject), KnownType(typeof(DcInstitutionInfo))]
public class DcSubjectInfo : DcSubjectPublicInfo
{
    [DataMember] public string UniqueSubjectIdentifier { get; set; }
}

[DataContract(Name = "DcInstitutionInfo", Namespace = Contract.Subject)]
public sealed class DcInstitutionInfo : DcSubjectInfo {}

[DataContract(Name = "DcProfile", Namespace = Contract.Data)]
public sealed class DcProfile
{
    [DataMember] public Guid ElectronicSubjectId { get; set; }
    [DataMember] public ProfileType ProfileType { get; set; }
}

[DataContract(Name = "DcMessage", Namespace = Contract.Data)]
public class DcMessage
{
    [DataMember(EmitDefaultValue = false)] public DateTime? DateReceived { get; set; }
    [DataMember(EmitDefaultValue = false)] public DateTime? DateSent { get; set; }
    [DataMember(EmitDefaultValue = false)] public int Id { get; set; }
    [DataMember(EmitDefaultValue = false)] public bool IsDraft { get; set; }
    [DataMember(EmitDefaultValue = false)] public DcProfile ReceiverProfile { get; set; }
    [DataMember(EmitDefaultValue = false)] public string Title { get; set; }
}

[DataContract(Name = "DcMessageDetails", Namespace = Contract.Data)]
public sealed class DcMessageDetails : DcMessage
{
    [DataMember(EmitDefaultValue = false)] public string MessageText { get; set; }
    public string DeliveryState(int requestedId)
    {
        if (Id != requestedId || IsDraft || !DateSent.HasValue)
            throw new SerializationException("Expected an already sent message.");
        return DateReceived.HasValue ? "Opened by recipient" : "Sent";
    }
}

internal static class Program
{
    internal static string Execute(ISentDelivery client, string operation, string[] fields)
    {
        if (operation == "recipient")
        {
            var guid = Guid.ParseExact(fields[1], "D");
            var subject = client.GetSubjectInfo(guid, null);
            if (subject == null || !subject.IsActivated || subject.ProfileType != ProfileType.Institution ||
                subject.ElectronicSubjectId != guid || subject.UniqueSubjectIdentifier != fields[0])
                throw new SerializationException("Unexpected TEST institution.");
            return "matched";
        }
        if (operation == "send")
        {
            if (!Regex.IsMatch(fields[0], @"\A[0-9]{9}([0-9]{4})?\z") ||
                !Regex.IsMatch(fields[1], @"\A[0-9a-f]{32}\z"))
                throw new FormatException();
            var message = new DcMessageDetails {Title = "GovAPI TEST " + fields[1], MessageText = Contract.Text};
            int id = client.SendMessage(message, ProfileType.Institution, fields[0], null, null, null, null);
            if (id <= 0) throw new SerializationException("Missing sent message ID.");
            return id.ToString(CultureInfo.InvariantCulture);
        }
        if (operation != "legacy" && operation != "read") throw new FormatException();
        int messageId = int.Parse(fields[0], CultureInfo.InvariantCulture);
        if (messageId <= 0) throw new FormatException();
        var result = client.GetSentMessageStatus(messageId, null);
        var state = result.DeliveryState(messageId);
        if (operation == "legacy") return state;
        if (result.ReceiverProfile == null || result.ReceiverProfile.ProfileType != ProfileType.Institution ||
            result.ReceiverProfile.ElectronicSubjectId != Guid.ParseExact(fields[1], "D") ||
            result.Title != "GovAPI TEST " + fields[2] || result.MessageText != Contract.Text)
            throw new SerializationException("Unexpected recipient or synthetic message.");
        if (!result.DateReceived.HasValue) return state;
        var stamp = result.DateReceived.Value;
        var sent = result.DateSent.Value;
        if ((stamp.Kind == DateTimeKind.Unspecified && sent.Kind == DateTimeKind.Unspecified && stamp < sent) ||
            (stamp.Kind != DateTimeKind.Unspecified && sent.Kind != DateTimeKind.Unspecified &&
             stamp.ToUniversalTime() < sent.ToUniversalTime()))
            throw new SerializationException("Opening precedes sending.");
        if (stamp.Kind != DateTimeKind.Unspecified) stamp = stamp.ToUniversalTime();
        return state + "\n" + stamp.ToString("yyyy-MM-dd'T'HH:mm:ss.FFFFFFFK", CultureInfo.InvariantCulture);
    }

    private static int Main()
    {
        const string endpoint = "https://edelivery-test-v2.egov.bg/Services/EDeliveryIntegrationService.svc";
        string command = Console.ReadLine();
        string operation = int.TryParse(command, out _) ? "legacy" : command;
        string[] fields = operation == "legacy" ? new[] {command} : new[] {Console.ReadLine(), Console.ReadLine(), Console.ReadLine()};
        var binding = new BasicHttpBinding(BasicHttpSecurityMode.TransportWithMessageCredential)
        {
            MessageEncoding = WSMessageEncoding.Mtom,
            MaxReceivedMessageSize = 10 * 1024 * 1024,
            OpenTimeout = TimeSpan.FromSeconds(10),
            SendTimeout = TimeSpan.FromSeconds(15),
            CloseTimeout = TimeSpan.FromSeconds(3)
        };
        binding.Security.Message.ClientCredentialType = BasicHttpMessageCredentialType.Certificate;
        var factory = new ChannelFactory<ISentDelivery>(binding, new EndpointAddress(endpoint));
        try
        {
            factory.Credentials.ClientCertificate.SetCertificate(StoreLocation.CurrentUser, StoreName.My,
                X509FindType.FindByThumbprint, Environment.GetEnvironmentVariable("GOVAPI_BG_CERT_THUMBPRINT"));
            var client = factory.CreateChannel();
            var state = Execute(client, operation, fields);
            try
            {
                ((IClientChannel)client).Close();
                factory.Close();
            }
            catch (CommunicationException) { factory.Abort(); }
            catch (TimeoutException) { factory.Abort(); }
            Console.WriteLine(state);
            return 0;
        }
        catch (Exception)
        {
            factory.Abort();
            return 1;
        }
    }
}
