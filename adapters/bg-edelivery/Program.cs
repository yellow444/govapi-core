using System;
using System.Runtime.Serialization;
using System.Security.Cryptography.X509Certificates;
using System.ServiceModel;

internal static class Contract
{
    public const string Service = "https://edelivery.egov.bg/services/integration";
    public const string Data = "http://schemas.datacontract.org/2004/07/EDelivery.Common.DataContracts";
}

[ServiceContract(Name = "IEDeliveryIntegrationService", Namespace = Contract.Service)]
public interface ISentDelivery
{
    [OperationContract(Action = Contract.Service + "/IEDeliveryIntegrationService/GetSentMessageStatus",
        ReplyAction = Contract.Service + "/IEDeliveryIntegrationService/GetSentMessageStatusResponse")]
    DcMessageDetails GetSentMessageStatus(int messageId, string operatorEGN);
}

[DataContract(Name = "DcMessage", Namespace = Contract.Data)]
public class DcMessage
{
    [DataMember] public DateTime? DateReceived { get; set; }
    [DataMember] public DateTime? DateSent { get; set; }
    [DataMember] public int Id { get; set; }
    [DataMember] public bool IsDraft { get; set; }
}

[DataContract(Name = "DcMessageDetails", Namespace = Contract.Data)]
public sealed class DcMessageDetails : DcMessage
{
    public string DeliveryState(int requestedId)
    {
        if (Id != requestedId || IsDraft || !DateSent.HasValue)
            throw new SerializationException("Expected an already sent message.");
        return DateReceived.HasValue ? "Opened by recipient" : "Sent";
    }
}

internal static class Program
{
    private static int Main()
    {
        const string endpoint = "https://edelivery-test-v2.egov.bg/Services/EDeliveryIntegrationService.svc";
        if (!int.TryParse(Console.ReadLine(), out int messageId) || messageId <= 0) return 1;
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
            var result = client.GetSentMessageStatus(messageId, null);
            var state = result.DeliveryState(messageId);
            ((IClientChannel)client).Close();
            factory.Close();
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
