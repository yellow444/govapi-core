"""Connect operator-configured aliases to provider-specific read-only status adapters."""

import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path

from adapters.drc_edef import ALIAS as CD_ALIAS, PILOT as CD_PILOT
from adapters.benin_emecef import ALIAS as BJ_ALIAS, PILOT as BJ_PILOT
from adapters.cyprus_notify import ALIAS as CY_ALIAS, PILOT as CY_PILOT
from adapters.norway_correspondence import ALIAS as NO_ALIAS, PILOT as NO_PILOT
from adapters.bg_pilot import ALIAS as BG_ALIAS, PILOT as BG_PILOT
from adapters.feap_pilot import ALIAS as PT_ALIAS, PILOT as PT_PILOT
from adapters.mydata_pilot import ALIAS as GR_ALIAS, PILOT as GR_PILOT
from adapters.anaf_pilot import ALIAS as RO_ALIAS, PILOT as RO_PILOT
from adapters.sfec_pilot import ALIAS as CG_ALIAS, PILOT as CG_PILOT
from adapters.italy_io_pilot import ALIAS as IO_ALIAS, PILOT as IO_PILOT
from adapters.myinvois_pilot import ALIAS as MY_ALIAS, PILOT as MY_PILOT
from adapters.caricom_mdex import ALIAS as MDEX_ALIAS, KIND as MDEX_KIND
from adapters.notify_status import NotifyStatus, NotifyStatusError
from adapters.public_cases import CanterburyResourceConsent, DanishResolution, EstonianInitiative, EXAMPLE, EXAMPLE_ALIAS, NswDevelopmentApplication
from adapters.submission_status import SubmissionStatusError as PublicReadError
from govapi_mcp.contracts import LOCAL_REFERENCE
from public_case_watch import WIPO_CASES, WIPO_LABELS, MALDIVES_APPEALS, PUBLIC_LABELS, fixed_alias, status_code


COUNTRY_ADAPTERS = {
    "sl": "nppa-signed-contract",
    **{cc: f"wipo-{cc}-domain-case" for cc in WIPO_CASES},
    "bj": "emecef-test-sale",
    "cd": "edef-test-sale",
    "cy": "cy-notify-test",
    "pg": "ipa-company-registration",
    "to": "revenue-company-consumption-tax",
    "sb": "company-haus-registration",
    "vc": "fsa-domestic-insurance-licence",
    "la": "fdd-laoreg-registered-product",
    "ae": "moiat-ecas-certificate",
    "ma": "onssa-plant-food-approval",
    "bt": "moit-bid-acceptance",
    "sc": "fsa-dealer-surrender",
    "az": "cbar-payment-licence",
    "mh": "rmi-nonresident-report",
    "by": "mns-grp-active-taxpayer",
    "bf": "dgi-sfe-approval",
    "et": "mor-receipt-book-order",
    "gd": "garfin-broker-registration-notice",
    "cm": "armp-procurement",
    "ss": "ppdaa-contract",
    "gw": "dgcp-procurement",
    "ni": "la-gaceta-publication",
    "lb": "ppa-procurement-lot",
    "ad": "raonador-complaint-report",
    "sn": "arcop-crd-inadmissible-appeal",
    "tl": "bctl-definitive-bank-licence",
    "mz": "intic-cloud-provider-register",
    "sz": "esppra-enpf-intention",
    "uz": "napp-exchange-licence-reissue",
    "lr": "ppcc-compiled-supplier-award",
    "li": "fma-trust-licence-change",
    "kw": "cbk-emoney-register",
    "gm": "gra-clearing-agent-directory",
    "ls": "lekuka-fiscal-receipt",
    "ir": "taxpayer-v2-invoice-inquiry",
    "kh": "cdc-qip-verification",
    "lc": "fsra-insurer-management",
    "kg": "ppa-archived-bid-award",
    "bs": "cbob-supervised-institution",
    "xk": "pprc-archived-supplier-award",
    "mo": "dsal-written-award",
    "ki": "cpu-procurement-award",
    "gh": "ghaneps-contract-award",
    "mn": "d-petition-support",
    "cn": "samr-retained-merger-clearance",
    "bo": "siat-piloto-batch",
    "kr": "kipris-patent-document",
    "bw": "cca-saved-merger-decision",
    "jp": "egov-shinsei-verification",
    "sa": "zatca-saved-sandbox-clearance",
    "mk": "mk-bureau-concluded-contract",
    "th": "bangkok-ocds-award",
    "bn": "judiciary-court-of-appeal",
    "dj": "cnmp-procurement",
    "ba": "ejn-award-notice",
    "za": "etenders-monthly",
    "be": "brussels-openpermits-planning",
    "ch": "curia-vista-petition",
    "il": "xplan-planning-stage",
    "se": "mina-meddelanden-test",
    "ua": "prozorro-public-complaint",
    "pt": "feap-preprod-invoice",
    "br": "sefaz-saved-nfe",
    "co": "dian-saved-validation",
    "bi": "obr-ebms-test-invoice",
    "lu": "chd-petition-edition",
    "lv": "bis-public-construction",
    "ar": "arca-wsfe-homologation",
    "mx": "sat-cfdi-status",
    "gr": "mydata-dev-transmitted-invoice",
    "rw": "rra-vsdc-receipt",
    "tn": "ttn-sftp-response",
    "ne": "secef-mcf-close",
    "rs": "sef-demo-sales-invoice",
    "cl": "sii-certification-upload",
    "py": "sifen-test-batch",
    "ee": "rahvaalgatus-initiative",
    "dk": "folketinget-resolution",
    "au": "nsw-development-application",
    "nz": "canterbury-resource-consent",
    "lt": "vmi-isaf-demo",
    "si": "furs-incoming-reply",
    "pe": "sunat-beta-ticket",
    "fj": "vms-sandbox-signed-invoice",
    "ws": "tims-vsdc-vendor-receipt",
    "vu": "vsms-vsdc-vendor-receipt",
    "sv": "dte-test-reception",
    "gt": "digifact-test-invoice",
    "ro": "anaf-invoice-test",
    "sk": "edesk-delivery-notice",
    "cv": "dnre-test-iud",
    "ao": "agt-homologation",
    "ge": "rs-waybill",
    "zw": "fdms-test-file",
    "ru": "epgu-test-gateway",
    "mt": "mita-delivery-report",
    "bd": "nothi-training",
    "nl": "open-zaak-status",
    "cg": "sfec-sandbox",
    "bg": "edelivery-test",
    "hu": "nav-invoice-test",
    "cr": "hacienda-sandbox",
    "eg": "eta-preprod",
    "ec": "sri-certification",
    "fr": "demarches-numeriques",
    "gb": "notify-status",
    "ca": "notify-status",
    "cz": "isds-test-status",
    "no": "dialogporten-test",
    "pl": "edoreczenia-int-task",
    "it": "app-io-message",
    "fi": "suomi-qa-events",
    "sg": "gebiz-awarded-tender",
    "my": "myinvois-sandbox",
    "mw": "malawi-eis-record-lookup",
    "md": "mnotify-test",
    "ie": "pleanala-public-case",
    "gy": "epa-public-exemption",
    "bb": "digital-register-formal-planning",
    "na": "nacc-merger-case",
    "id": "central-java-laporgub",
    "hn": "cdpc-merger-notification",
    "tt": "ema-environmental-clearance",
    "tz": "ppaa-appeal-decision",
    "tw": "join-national-proposal",
    "vn": "hue-field-report",
    "jm": "gojep-contract-award",
    "mv": "tat-public-appeal",
    "lk": "rti-published-order",
    "ke": "pparb-signed-decision",
    "in": "cci-combination-approval",
    "ng": "nafdac-greenbook",
    "bh": "bahrain-tender-opening",
    "dm": "physical-planning-subdivision-decision",
    "nr": "land-transfer-gazette",
    "ga": "mining-permit-gazette",
    "hr": "constitutional-complaint-gazette",
    "tr": "rekabet-merger-decision",
    "ug": "ppda-tribunal-decision",
    "mc": "legimonaco-planning-ruling",
    "sm": "upte-land-resolution",
    "ph": "gppb-procurement-opinion",
    "hk": "tpb-quarterly-decision",
    "us": "uscis-sandbox",
}


class ProviderStatusError(Exception):
    pass


def setting(name):
    if value := os.environ.get(name, "").strip():
        return value
    raise ValueError(f"Set {name} in the local Core environment.")


def bind_provider(country, references, config_dir=None):
    if country == "za":
        from adapters.south_african_procurement import TreasuryProcurement

        return TreasuryProcurement(config_dir, references), PublicReadError, "National Treasury (South Africa) eTenders"
    if country == "gb":
        from adapters.fsa_food_hygiene import FsaFoodHygiene, FsaRatingError, parse_reference

        fsa_aliases = {alias: value for alias, value in references.items() if value.startswith("fhrs:")}
        notify_aliases = {alias: value for alias, value in references.items() if not value.startswith("fhrs:")}
        for value in fsa_aliases.values():
            parse_reference(value)
        fsa = FsaFoodHygiene() if fsa_aliases else None
        notify = NotifyStatus(country, setting("GOVAPI_GB_STATUS_KEY")) if notify_aliases else None

        class GbStatus:
            def status(self, reference):
                if reference.startswith("fhrs:"):
                    return fsa.status(reference)
                return notify.status(reference)

        if notify_aliases and not fsa_aliases:
            kind = "delivery"
        elif notify_aliases:
            kind = "delivery / FSA public hygiene rating"
        else:
            kind = "FSA public hygiene rating"
        return GbStatus(), (FsaRatingError, NotifyStatusError), kind
    if country == "sg":
        from adapters.singapore_gebiz import GebizReadError, SingaporeGebiz

        return SingaporeGebiz(), GebizReadError, "GeBIZ published tender result"
    if country == "bo":
        from adapters.bolivia_siat import MassBatch

        client = MassBatch(*(setting("GOVAPI_BO_" + name) for name in
                             ("TOKEN", "SYSTEM", "NIT", "BRANCH", "POINT", "MODE", "CUIS", "CUFD")))
        return client, PublicReadError, "SIAT PILOTO mass invoice batch"
    if country == "kr":
        from adapters.korea_kipris import KiprisDocument

        reader = KiprisDocument(os.environ.get("GOVAPI_KR_KIPRIS_KEY", "").strip(),
                                os.environ.get("GOVAPI_KR_HISTORY_DIR", "").strip(), references)
        return reader, PublicReadError, "KIPRISPlus patent document"
    if country == "jp":
        from adapters.japan_egov import JapanEgovVerification, KIND

        return JapanEgovVerification(setting("GOVAPI_JP_STATUS_TOKEN")), PublicReadError, KIND
    if country == "sa":
        from adapters.saudi_clearance import SaudiClearance, SubmissionStatusError

        return SaudiClearance(setting("GOVAPI_SA_CLEARANCE_DIR")), SubmissionStatusError, "Saved sandbox invoice clearance"
    if country == "mk":
        from adapters.macedonian_contracts import MacedonianContract

        return MacedonianContract(setting("GOVAPI_MK_CONTRACTS_DIR")), PublicReadError, "Bureau concluded-contract entry"
    if country == "th":
        from adapters.bangkok_awards import BangkokAward

        return BangkokAward(setting("GOVAPI_TH_BMA_ARCHIVE")), PublicReadError, "Bangkok municipal procurement award entry"
    if country == "bn":
        from adapters.brunei_judgments import BruneiAppealJudgment

        return BruneiAppealJudgment(), PublicReadError, "Brunei Court of Appeal judgment"
    if country == "dj":
        from adapters.djibouti_cnmp import DjiboutiProcurement, binding

        for reference in references.values():
            binding(reference.strip())
        return DjiboutiProcurement(), PublicReadError, "CNMP public procurement"
    if country == "ba":
        from adapters.bosnia_award import BosnianAwardNotice

        return BosnianAwardNotice(), PublicReadError, "e-Nabavke procurement"
    if country == "be":
        from adapters.brussels_permits import BrusselsPlanningPermit, SubmissionStatusError

        return BrusselsPlanningPermit(), SubmissionStatusError, "Brussels public planning permit"
    if country == "ch":
        from adapters.zurich_reports import SwissPublicRecord

        kind = "Swiss public record" if any(ref.strip().startswith("zuerich:") for ref in references.values()) else "Federal Assembly petition"
        return SwissPublicRecord(), PublicReadError, kind
    if country == "lv":
        from adapters.latvia_bis import ConstructionCase, SubmissionStatusError

        return ConstructionCase(), SubmissionStatusError, "BIS construction case"
    if country == "il":
        from adapters.israel_xplan import XplanStage

        return XplanStage(), PublicReadError, "XPLAN published planning stage"
    if country == "se":
        from adapters.sweden_digital_mail import MinaMessageStatus, SubmissionStatusError

        client = MinaMessageStatus(setting("GOVAPI_SE_SENDER"), setting("GOVAPI_SE_TEST_CERT"),
                                   setting("GOVAPI_SE_TEST_KEY"), os.environ.get("GOVAPI_SE_TEST_KEY_PASSWORD"), references)
        return client, SubmissionStatusError, "Mina meddelanden distribution"
    if country == "ua":
        from adapters.ukraine_prozorro import ProcurementComplaint, SubmissionStatusError

        return ProcurementComplaint(), SubmissionStatusError, "Prozorro procurement complaint"
    if country == "pt":
        from adapters.portugal_feap import FeapPreproduction, SubmissionStatusError

        client = FeapPreproduction(setting("GOVAPI_PT_PPR_TOKEN"), setting("GOVAPI_PT_SUPPLIER_VAT"))
        return client, SubmissionStatusError, "FE-AP invoice"
    if country == "br":
        from adapters.brazil_nfe import BrazilNfeProtocolReader, SubmissionStatusError

        return BrazilNfeProtocolReader(setting("GOVAPI_BR_STATUS_DIR")), SubmissionStatusError, "saved NF-e protocol"
    if country == "co":
        from adapters.colombia_dian import DianApplicationResponseReader, SubmissionStatusError

        return DianApplicationResponseReader(setting("GOVAPI_CO_STATUS_DIR")), SubmissionStatusError, "saved DIAN validation"
    if country == "ne":
        from adapters.niger_secef import KIND, NigerMcf

        client = NigerMcf(setting("GOVAPI_NE_RECEIPT_DIR"), setting("GOVAPI_NE_NIF"),
                          setting("GOVAPI_NE_DEVICE"), setting("GOVAPI_NE_ENVIRONMENT"))
        return client, PublicReadError, KIND
    if country == "tn":
        from adapters.tunisia_sftp import KIND, RetainedInvoice

        return RetainedInvoice(setting("GOVAPI_TN_TEST_SFTP_DIR"), setting("GOVAPI_TN_ISSUER")), PublicReadError, KIND
    if country == "rw":
        from adapters.rwanda_vsdc import KIND, VsdcReceipt

        return VsdcReceipt(setting("GOVAPI_RW_RECEIPT_DIR"), setting("GOVAPI_RW_TIN"), setting("GOVAPI_RW_BRANCH")), PublicReadError, KIND
    if country == "bi":
        from adapters.burundi_ebms import EbmsTestInvoice, SubmissionStatusError

        return EbmsTestInvoice(setting("GOVAPI_BI_TEST_TOKEN")), SubmissionStatusError, "EBMS invoice register"
    if country == "lu":
        from adapters.luxembourg_petitions import LuxembourgPetition

        return LuxembourgPetition(), PublicReadError, "published petition snapshot"
    if country == "ar":
        from adapters.argentina_wsfe import ArgentinaVoucher, SubmissionStatusError

        client = ArgentinaVoucher(setting("GOVAPI_AR_HOMO_CUIT"), setting("GOVAPI_AR_HOMO_TOKEN"),
                                  setting("GOVAPI_AR_HOMO_SIGN"))
        return client, SubmissionStatusError, "electronic voucher authorization"
    if country == "mx":
        from adapters.mexico_cfdi import CfdiStatus, SubmissionStatusError

        return CfdiStatus(), SubmissionStatusError, "CFDI fiscal invoice"
    if country == "gr":
        from adapters.greece_mydata import MyDataReader, SubmissionStatusError

        client = MyDataReader(setting("GOVAPI_GR_DEV_USER"), setting("GOVAPI_GR_DEV_SUBSCRIPTION_KEY"))
        return client, SubmissionStatusError, "transmitted invoice registration"
    if country == "rs":
        from adapters.serbia_sef import SefStatus, SubmissionStatusError

        return SefStatus(setting("GOVAPI_RS_DEMO_KEY")), SubmissionStatusError, "SEF sales invoice"
    if country == "cl":
        from adapters.southern_cone import ChileanUpload, SubmissionStatusError

        return ChileanUpload(setting("GOVAPI_CL_RUT"), setting("GOVAPI_CL_TOKEN")), SubmissionStatusError, "DTE upload"
    if country == "py":
        from adapters.southern_cone import ParaguayBatch, SubmissionStatusError

        client = ParaguayBatch(setting("GOVAPI_PY_CERT_FILE"), setting("GOVAPI_PY_KEY_FILE"),
                               os.environ.get("GOVAPI_PY_KEY_PASSWORD"), setting("GOVAPI_PY_SEQUENCE_DB"),
                               setting("GOVAPI_PY_SEQUENCE_FIRST"), setting("GOVAPI_PY_SEQUENCE_LAST"))
        return client, SubmissionStatusError, "SIFEN document in batch"
    if country == "au":
        return NswDevelopmentApplication(), PublicReadError, "NSW development application"
    if country == "nz":
        return CanterburyResourceConsent(), PublicReadError, "Environment Canterbury resource consent"
    if country == "ee":
        return EstonianInitiative(), PublicReadError, "Rahvaalgatus initiative"
    if country == "dk":
        return DanishResolution(), PublicReadError, "Folketinget resolution proposal"
    if country == "lt":
        from adapters.lithuanian_isaf import IsafDemo, SubmissionStatusError

        client = IsafDemo(setting("GOVAPI_LT_CERT_FILE"), setting("GOVAPI_LT_KEY_FILE"),
                          os.environ.get("GOVAPI_LT_KEY_PASSWORD"))
        return client, SubmissionStatusError, "VAT invoice register file"
    if country == "si":
        from adapters.slovenian_edavki import EdavkiBetaReply, SubmissionStatusError

        client = EdavkiBetaReply(setting("GOVAPI_SI_SESSION_HANDLE"), setting("GOVAPI_SI_CERT_FILE"),
                                 setting("GOVAPI_SI_KEY_FILE"), os.environ.get("GOVAPI_SI_KEY_PASSWORD"))
        return client, SubmissionStatusError, "incoming tax authority reply"
    if country == "pe":
        from adapters.peru_sunat import SunatBeta, SubmissionStatusError

        return SunatBeta(setting("GOVAPI_PE_BETA_USERNAME"), setting("GOVAPI_PE_BETA_PASSWORD")), SubmissionStatusError, "fiscal batch processing"
    if country == "sv":
        from adapters.central_american_invoices import SalvadoranDteTest, SubmissionStatusError

        client = SalvadoranDteTest(setting("GOVAPI_SV_STATUS_TOKEN"), setting("GOVAPI_SV_STATUS_ISSUER"))
        return client, SubmissionStatusError, "DTE reception"
    if country == "gt":
        from adapters.central_american_invoices import GuatemalanDigifactTest, SubmissionStatusError

        client = GuatemalanDigifactTest(setting("GOVAPI_GT_STATUS_TOKEN"), setting("GOVAPI_GT_STATUS_ISSUER"),
                                        setting("GOVAPI_GT_STATUS_USERNAME"))
        return client, SubmissionStatusError, "certifier invoice record"
    if country in ("fj", "ws", "vu"):
        from adapters.fiji_taxcore import TaxCoreSandbox, SubmissionStatusError

        prefix = "GOVAPI_" + country.upper() + "_STATUS_"

        def credential(name):
            if country == "fj":
                return setting(prefix + name)
            return os.environ.get(prefix + name, "").strip()

        client = TaxCoreSandbox(
            credential("ORIGIN"), credential("PAC"), credential("CERT_FILE"), credential("KEY_FILE"),
            os.environ.get(prefix + "KEY_PASSWORD"), os.environ.get(prefix + "CA_FILE"),
            country=country, issuer=setting(prefix + "ISSUER") if country != "fj" else None,
        )
        return client, SubmissionStatusError, "signed fiscal invoice"
    if country == "ro":
        from adapters.anaf_status import AnafInvoiceTest, SubmissionStatusError

        return AnafInvoiceTest(setting("GOVAPI_RO_STATUS_TOKEN")), SubmissionStatusError, "invoice processing"
    if country == "sk":
        from adapters.slovak_edesk import EdeskNotice, SubmissionStatusError

        if os.environ.get("UPVS_ENV") != "fix":
            raise ValueError("Set UPVS_ENV=fix from your dedicated Slovak FIX gateway configuration.")
        try:
            client = EdeskNotice(setting("GOVAPI_SK_GATEWAY_PORT"), setting("GOVAPI_SK_GATEWAY_SUBJECT"),
                                 setting("GOVAPI_SK_GATEWAY_KEY"))
        except ImportError:
            raise ValueError("Install cryptography in the Core environment to use the Slovak gateway.") from None
        return client, SubmissionStatusError, "eDesk delivery notice"
    if country == "cv":
        from adapters.lusophone_fiscal import CaboVerdeDfeTest, SubmissionStatusError

        return CaboVerdeDfeTest(setting("GOVAPI_CV_STATUS_TOKEN")), SubmissionStatusError, "fiscal document"
    if country == "ao":
        from adapters.lusophone_fiscal import AngolanFilingHomologation, SubmissionStatusError

        client = AngolanFilingHomologation(setting("GOVAPI_AO_STATUS_USERNAME"), setting("GOVAPI_AO_STATUS_PASSWORD"),
                                          setting("GOVAPI_AO_STATUS_PROFILE"))
        return client, SubmissionStatusError, "invoice filing batch"
    if country == "ge":
        from adapters.georgia_waybill import GeorgiaWaybill, WaybillStatusError

        client = GeorgiaWaybill(setting("GOVAPI_GE_STATUS_USERNAME"), setting("GOVAPI_GE_STATUS_PASSWORD"))
        return client, WaybillStatusError, "waybill"
    if country == "zw":
        from adapters.zimbabwe_fdms import FdmsFileTest, FdmsStatusError

        client = FdmsFileTest(
            setting("GOVAPI_ZW_STATUS_DEVICE"), setting("GOVAPI_ZW_STATUS_MODEL"),
            setting("GOVAPI_ZW_STATUS_VERSION"), setting("GOVAPI_ZW_STATUS_CERT_FILE"),
            setting("GOVAPI_ZW_STATUS_KEY_FILE"), os.environ.get("GOVAPI_ZW_STATUS_KEY_PASSWORD"),
        )
        return client, FdmsStatusError, "fiscal file processing"
    if country == "ru":
        from adapters.epgu_gateway import EpguTestGateway, SubmissionStatusError

        client = EpguTestGateway(setting("GOVAPI_RU_GATEWAY_PORT"), setting("GOVAPI_RU_GATEWAY_SESSION"))
        return client, SubmissionStatusError, "EPGU application"
    if country == "mt":
        from adapters.malta_notifications import MaltaNotifications, SubmissionStatusError

        client = MaltaNotifications(setting("GOVAPI_MT_STATUS_KEY"), setting("GOVAPI_MT_STATUS_SECRET"))
        return client, SubmissionStatusError, "outbound delivery"
    if country == "bd":
        from adapters.bangladesh_award import BangladeshAward, BangladeshServices
        from adapters.nothi_tracking import NothiTraining, SubmissionStatusError

        has_award = any(ref.strip().startswith("bppa:") for ref in references.values())
        if not has_award:
            return NothiTraining(setting("GOVAPI_BD_STATUS_TOKEN")), SubmissionStatusError, "DAK movement"
        has_dak = any(not ref.strip().startswith("bppa:") for ref in references.values())
        office = NothiTraining(setting("GOVAPI_BD_STATUS_TOKEN")) if has_dak else None
        awards = BangladeshAward(os.environ.get("GOVAPI_BD_AWARD_DIR"))
        return BangladeshServices(awards, office), SubmissionStatusError, "Bangladesh filing or award"
    if country == "nl":
        from adapters.open_zaak import OpenZaak, OpenZaakError

        client = OpenZaak(setting("GOVAPI_NL_STATUS_ORIGIN"), setting("GOVAPI_NL_STATUS_TOKEN"))
        return client, OpenZaakError, "municipal case"
    if country == "cd":
        raise ValueError("Use --edef-test-dir for the single e-DEF TEST sale.")
    if country == "bj":
        raise ValueError("Use --emecef-test-dir for the single e-MECeF TEST sale.")
    if country == "cy":
        raise ValueError("Use --cy-notify-test-dir for the fixed CY Notify TEST receipt.")
    if country == "cg":
        from adapters.sfec import SfecSandbox, SubmissionStatusError

        return SfecSandbox(setting("GOVAPI_CG_STATUS_KEY")), SubmissionStatusError, "fiscal certification"
    if country == "bg":
        from adapters.bg_delivery import BulgarianDelivery, BulgarianDeliveryError

        return BulgarianDelivery(setting("GOVAPI_BG_CERT_THUMBPRINT")), BulgarianDeliveryError, "outbound delivery"
    if country == "hu":
        from adapters.hungary_nav import NavInvoiceTest, NavStatusError

        client = NavInvoiceTest(setting("GOVAPI_HU_LOGIN"), setting("GOVAPI_HU_PASSWORD"),
                                setting("GOVAPI_HU_TAX_NUMBER"), setting("GOVAPI_HU_SIGNING_KEY"),
                                setting("GOVAPI_HU_SOFTWARE_ID"), setting("GOVAPI_HU_DEVELOPER_NAME"),
                                setting("GOVAPI_HU_DEVELOPER_CONTACT"))
        return client, NavStatusError, "invoice report processing"
    if country == "cr":
        from adapters.tax_validation import HaciendaSandbox, SubmissionStatusError

        return HaciendaSandbox(setting("GOVAPI_CR_STATUS_TOKEN")), SubmissionStatusError, "tax document validation"
    if country == "eg":
        from adapters.tax_validation import EtaPreprod, SubmissionStatusError

        return EtaPreprod(setting("GOVAPI_EG_STATUS_TOKEN")), SubmissionStatusError, "e-invoice batch"
    if country == "ec":
        from adapters.ecuador_sri import SriCertification, SriStatusError

        return SriCertification(), SriStatusError, "tax document authorization"
    if country == "fr":
        from adapters.demarches_numeriques import DemarchesNumeriques, DemarchesNumeriquesError

        return DemarchesNumeriques(setting("GOVAPI_FR_STATUS_TOKEN")), DemarchesNumeriquesError, "application"
    if country == "us":
        from adapters.uscis import UscisError, UscisSandbox

        from adapters.chicago_311 import ChicagoError, KIND, USRecords

        modes = {ref.strip().startswith("chicago:") for ref in references.values()}
        uscis = None
        if False in modes:
            uscis = UscisSandbox(setting("GOVAPI_US_STATUS_CLIENT_ID"), setting("GOVAPI_US_STATUS_CLIENT_SECRET"))
        if True not in modes:
            return uscis, UscisError, "sandbox case"
        reader = USRecords(uscis, config_dir, references)
        return reader, (UscisError, ChicagoError), "US records" if uscis else KIND
    if country == "cz":
        from adapters.isds_status import IsdsStatusError, IsdsTestStatus

        client = IsdsTestStatus(setting("GOVAPI_CZ_STATUS_USERNAME"), setting("GOVAPI_CZ_STATUS_PASSWORD"),
                                os.environ.get("GOVAPI_CZ_TEST_OPERATION_DIR"))
        return client, IsdsStatusError, "delivery"
    if country == "no":
        from adapters.dialogporten import DialogportenError, DialogportenTest

        return DialogportenTest(setting("GOVAPI_NO_STATUS_TOKEN")), DialogportenError, "dialog"
    if country == "pl":
        from adapters.submission_status import EDoreczeniaInt, SubmissionStatusError

        from adapters.ksef_buyer import KIND, NUMBER, KsefBuyer, PolishRecords

        selections = [(alias, value.strip()) for alias, value in references.items() if value.strip().startswith("buyer:")]
        if not selections:
            return EDoreczeniaInt(setting("GOVAPI_PL_STATUS_TOKEN"), setting("GOVAPI_PL_STATUS_MAILBOX")), SubmissionStatusError, "dispatch task"
        alias, selector = selections[0]
        if len(selections) != 1 or not fixed_alias(alias) or alias.startswith("local-") or not NUMBER.fullmatch(selector):
            raise ValueError("Use one fixed buyer alias separate from issuer operations.")
        buyer = KsefBuyer(setting("GOVAPI_PL_BUYER_DIR"))
        dispatch = None
        if len(references) > 1:
            dispatch = EDoreczeniaInt(setting("GOVAPI_PL_STATUS_TOKEN"), setting("GOVAPI_PL_STATUS_MAILBOX"))
        return PolishRecords(buyer, dispatch), SubmissionStatusError, "Polish records" if dispatch else KIND
    if country == "it":
        from adapters.message_status import AppIoMessages, SubmissionStatusError

        return AppIoMessages(setting("GOVAPI_IT_STATUS_KEY")), SubmissionStatusError, "message sending"
    if country == "fi":
        from adapters.message_status import SuomiMessagesQA, SubmissionStatusError

        from adapters.helsinki_feedback import FinlandRecords, KIND, REFERENCE
        from adapters.prh_company_status import KIND as PRH_KIND, PrhCompanyStatus, parse_reference as parse_prh_reference

        values = [ref.strip() for ref in references.values()]
        public = [ref for ref in values if ref.startswith("helsinki:")]
        prh_refs = [ref for ref in values if ref.startswith("prh:")]
        if any(not REFERENCE.fullmatch(ref) for ref in public):
            raise ValueError("Invalid Helsinki public feedback reference.")
        for ref in prh_refs:
            parse_prh_reference(ref)
        qa_refs = [ref for ref in values if not ref.startswith(("helsinki:", "prh:"))]
        qa = None
        if qa_refs:
            qa = SuomiMessagesQA(setting("GOVAPI_FI_STATUS_TOKEN"), setting("GOVAPI_FI_STATUS_SERVICE"), qa_refs)
        if not public and not prh_refs:
            return qa, SubmissionStatusError, "outbound message event"
        kind = "Finnish records" if qa_refs or (public and prh_refs) else PRH_KIND if prh_refs else KIND
        return FinlandRecords(qa, PrhCompanyStatus() if prh_refs else None), SubmissionStatusError, kind
    if country == "my":
        from adapters.submission_status import MyInvoisSandbox, SubmissionStatusError

        return MyInvoisSandbox(setting("GOVAPI_MY_STATUS_TOKEN")), SubmissionStatusError, "e-invoice batch"
    if country == "mw":
        from adapters.malawi_eis import MalawiInvoiceLookup, SubmissionStatusError

        return MalawiInvoiceLookup(setting("GOVAPI_MW_STATUS_DIR")), SubmissionStatusError, "saved MRA invoice lookup"
    if country == "md":
        from adapters.mnotify import MNotifyTestStore, SubmissionStatusError

        return MNotifyTestStore(setting("GOVAPI_MD_TEST_DIR"), None,
                                 setting("GOVAPI_MD_TEST_CERT"), setting("GOVAPI_MD_TEST_KEY")), SubmissionStatusError, "MNotify TEST notification"
    if country == "hk":
        from adapters.hong_kong_planning import HongKongPlanningDecision, SubmissionStatusError

        return HongKongPlanningDecision(), SubmissionStatusError, "Town Planning Board decision in the selected quarter"
    if country == "ph":
        from adapters.philippines_gppb import PhilippinePublicRecord, SubmissionStatusError

        return PhilippinePublicRecord(), SubmissionStatusError, "Philippine public record"
    if country == "vn":
        from adapters.vietnam_hue import HueFieldReport, SubmissionStatusError

        return HueFieldReport(), SubmissionStatusError, "Huế public field report"
    if country == "tz":
        from adapters.tanzania_appeals import TanzaniaAppeal

        return TanzaniaAppeal(), PublicReadError, "PPAA procurement appeal decision register"
    if country == "tt":
        from adapters.trinidad_clearance import TrinidadClearance

        return TrinidadClearance(), PublicReadError, "Certificate of Environmental Clearance"
    if country == "tw":
        from adapters.taiwan_join import TaiwanJoin, SubmissionStatusError

        return TaiwanJoin(), SubmissionStatusError, "JOIN public policy proposal"
    if country == "gy":
        from adapters.guyana_environment import GuyanaExemptionNotice, SubmissionStatusError

        return GuyanaExemptionNotice(), SubmissionStatusError, "EPA environmental screening notice"
    if country == "sm":
        from adapters.san_marino_land import SanMarinoLandResolution, SubmissionStatusError

        return SanMarinoLandResolution(), SubmissionStatusError, "UPTE land-acquisition resolution"
    if country == "mc":
        from adapters.monaco_planning import MonacoPlanningRuling, SubmissionStatusError

        return MonacoPlanningRuling(), SubmissionStatusError, "Legimonaco building permit court ruling"
    if country == "sb":
        from adapters.solomon_company_haus import SolomonCompanyRegister

        return SolomonCompanyRegister(setting("GOVAPI_SB_COMPANY_DIR")), PublicReadError, "Company Haus registration in a saved public search"
    if country == "pg":
        from adapters.pacific_company_register import PacificCompanyRegister

        return PacificCompanyRegister(country), PublicReadError, "Public company registration"
    if country == "to":
        from adapters.tonga_consumption_tax import TongaConsumptionTax

        return TongaConsumptionTax(), PublicReadError, "Company consumption tax registration"
    if country == "vc":
        from adapters.vincent_insurers import VincentInsurance

        return VincentInsurance(), PublicReadError, "Domestic insurance licence"
    if country == "la":
        from adapters.lao_laoreg import LaoRegisteredProduct

        return LaoRegisteredProduct(), PublicReadError, "FDD product registration"
    if country == "ae":
        from adapters.uae_ecas import EmiratesConformity

        return EmiratesConformity(), PublicReadError, "ECAS product conformity certificate"
    if country == "ma":
        from adapters.morocco_onssa import MoroccoApproval

        return MoroccoApproval(os.environ.get("GOVAPI_MA_APPROVAL_DIR")), PublicReadError, "Plant-food establishment approval"
    if country == "bt":
        from adapters.bhutan_acceptance import BhutanAcceptance

        return BhutanAcceptance(os.environ.get("GOVAPI_BT_LETTER_DIR")), PublicReadError, "e-GP letter of acceptance"
    if country == "sc":
        from adapters.seychelles_fsa import DealerSurrender

        return DealerSurrender(os.environ.get("GOVAPI_SC_NOTICE_DIR")), PublicReadError, "FSA securities dealer surrender"
    if country == "az":
        from adapters.azerbaijan_payments import PaymentLicence

        return PaymentLicence(), PublicReadError, "Central Bank payment institution licence"
    if country == "mh":
        from adapters.marshall_entity_report import MarshallEntityReport

        return MarshallEntityReport(setting("GOVAPI_MH_REPORT_DIR")), PublicReadError, "RMI non-resident entity report"
    if country == "by":
        from adapters.belarus_taxpayer import BelarusRecords

        return BelarusRecords(os.environ.get("GOVAPI_BY_SPT_DIR")), PublicReadError, "MNS public taxpayer registration"
    if country == "bf":
        from adapters.burkina_sfe import SoftwareApproval, selector

        for reference in references.values():
            selector(reference.strip())
        return SoftwareApproval(), PublicReadError, "DGI billing software approval"
    if country == "sl":
        from adapters.sierra_leone_contracts import NppaContract, selector

        for reference in references.values():
            selector(reference.strip())
        return NppaContract(), PublicReadError, "NPPA published contract"
    if country in WIPO_CASES:
        from adapters.wipo_domain_case import WipoDomainCase, selector

        for reference in references.values():
            selector(reference.strip(), country)
        return WipoDomainCase(country), PublicReadError, f"WIPO {WIPO_CASES[country][0]} domain dispute"
    if country == "et":
        from adapters.ethiopia_receipt_order import ReceiptBookOrder, selector

        for reference in references.values():
            selector(reference.strip())
        return ReceiptBookOrder(), PublicReadError, "MoR receipt-book order"
    if country == "gd":
        from adapters.grenada_broker_notice import BrokerRegistrationNotice, selector

        for reference in references.values():
            selector(reference.strip())
        return BrokerRegistrationNotice(), PublicReadError, "GARFIN insurance broker registration notice"
    if country == "cm":
        from adapters.cameroon_procurement import ARMP, selector

        for reference in references.values():
            selector(reference.strip())
        return ARMP(), PublicReadError, "ARMP procurement publications"
    if country == "ss":
        from adapters.south_sudan_contract import PPDAA, selector

        for reference in references.values():
            selector(reference.strip())
        return PPDAA(), PublicReadError, "PPDAA contract award"
    if country == "gw":
        from adapters.guinea_bissau_procurement import DGCP, selector

        for reference in references.values():
            selector(reference.strip())
        return DGCP(), PublicReadError, "DGCP procurement"
    if country == "ni":
        from adapters.nicaragua_gaceta import LaGaceta, selector

        for reference in references.values():
            selector(reference.strip())
        return LaGaceta(), PublicReadError, "La Gaceta publication"
    if country == "lb":
        from adapters.lebanon_procurement import LebanonProcurement, selector

        for reference in references.values():
            selector(reference.strip())
        return LebanonProcurement(setting("GOVAPI_LB_PPA_DIR")), PublicReadError, "Lebanon PPA procurement lot"
    if country == "ad":
        from adapters.andorra_ombudsman import ComplaintReports, selector

        for reference in references.values():
            selector(reference.strip())
        return ComplaintReports(setting("GOVAPI_AD_REPORT_DIR")), PublicReadError, "Ombudsman complaint report"
    if country == "sn":
        from adapters.senegal_procurement_appeal import SenegalProcurementAppeal

        return SenegalProcurementAppeal(setting("GOVAPI_SN_DECISION_DIR")), PublicReadError, "ARCOP CRD procurement appeal decision"
    if country == "mz":
        from adapters.mozambique_intic import CloudRegister, entity_name

        for reference in references.values():
            entity_name(reference.strip())
        return CloudRegister(), PublicReadError, "INTIC cloud provider register"
    if country == "tl":
        from adapters.timor_bank_licence import TimorBankGrant

        return TimorBankGrant(), PublicReadError, "BCTL definitive bank licence announcement"
    if country == "sz":
        from adapters.eswatini_intention import EswatiniIntention

        return EswatiniIntention(os.environ.get("GOVAPI_SZ_NOTICE_DIR")), PublicReadError, "ENPF intention to award"
    if country == "uz":
        from adapters.uzbekistan_napp import NappExchange

        return NappExchange(os.environ.get("GOVAPI_UZ_NAPP_DIR")), PublicReadError, "NAPP crypto-exchange licence reissue"
    if country == "lr":
        from adapters.liberia_award import ARCHIVE_REFERENCE, LiberiaAward

        directory = os.environ.get("GOVAPI_LR_AWARD_DIR", "").strip()
        if any(not ARCHIVE_REFERENCE.fullmatch(ref.strip()) for ref in references.values()):
            directory = setting("GOVAPI_LR_AWARD_DIR")
        return LiberiaAward(directory), PublicReadError, "Supplier in a Liberia PPCC award"
    if country == "lc":
        from adapters.saint_lucia_fsra import FsraManagedInsurer

        return FsraManagedInsurer(), PublicReadError, "FSRA insurer registration"
    if country == "ls":
        from adapters.lesotho_lekuka_receipt import LekukaStatus, validate_selection

        for reference in references.values():
            validate_selection(reference.strip())
        return LekukaStatus(), PublicReadError, "Lekuka fiscal receipt"
    if country == "ir":
        from adapters.iran_invoice_live import TaxpayerInvoices

        return TaxpayerInvoices(references, config_dir), PublicReadError, "Taxpayer v2 invoice processing"
    if country == "kh":
        from adapters.cambodia_qip import CdcVerification, selector

        for reference in references.values():
            selector(reference.strip())
        return CdcVerification(setting("GOVAPI_KH_EVIDENCE_DIR")), PublicReadError, "CDC QIP certificate verification"
    if country == "gm":
        from adapters.gambia_clearing_agents import GambiaClearingAgent

        return GambiaClearingAgent(), PublicReadError, "GRA clearing agent directory entry"
    if country == "kw":
        from adapters.kuwait_cbk import KuwaitEmoneyRegister

        return KuwaitEmoneyRegister(), PublicReadError, "CBK e-money service provider"
    if country == "li":
        from adapters.liechtenstein_fma import FmaTrustLicence

        return FmaTrustLicence(setting("GOVAPI_LI_FMA_DIR")), PublicReadError, "FMA trust company licence change"
    if country == "kg":
        from adapters.kyrgyz_procurement import KyrgyzAward

        return KyrgyzAward(setting("GOVAPI_KG_AWARD_DIR")), PublicReadError, "Kyrgyz historical procurement award"
    if country == "bs":
        from adapters.bahamas_central_bank import BahamasSupervisedInstitution

        return BahamasSupervisedInstitution(setting("GOVAPI_BS_REGISTER_FILE")), PublicReadError, "Central Bank supervised institution in a saved register"
    if country == "xk":
        from adapters.kosovo_procurement import KosovoAward

        return KosovoAward(setting("GOVAPI_XK_AWARD_DIR")), PublicReadError, "Supplier in archived Kosovo PPRC award"
    if country == "mo":
        from adapters.macao_dsal import MacaoDsalAward

        return MacaoDsalAward(), PublicReadError, "DSAL written consultation award"
    if country == "ki":
        from adapters.kiribati_award import ProcurementAward, selector

        for reference in references.values():
            selector(reference.strip())
        return ProcurementAward(), PublicReadError, "CPU medium-value procurement award"
    if country == "gh":
        from adapters.ghana_award import GhanaAwardNotice

        return GhanaAwardNotice(os.environ.get("GOVAPI_GH_AWARD_DIR")), PublicReadError, "GHANEPS contract award"
    if country == "mn":
        from adapters.mongolia_petition import MongoliaPetition

        return MongoliaPetition(), PublicReadError, "Public parliamentary petition"
    if country == "cn":
        from adapters.china_samr import ChinaMergerClearance

        return ChinaMergerClearance(setting("GOVAPI_CN_CLEARANCE_DIR")), PublicReadError, "SAMR merger review"
    if country == "ng":
        from adapters.nigeria_greenbook import NigeriaGreenbook

        return NigeriaGreenbook(), PublicReadError, "Public drug registration"
    if country == "bh":
        from adapters.bahrain_opening import BahrainOpening

        return BahrainOpening(setting("GOVAPI_BH_REPORTS_DIR")), PublicReadError, "Retained supplier bid opening report"
    if country == "dm":
        from adapters.dominica_subdivision import SubdivisionDecision, selector

        for reference in references.values():
            selector(reference.strip())
        return SubdivisionDecision(), PublicReadError, "Land subdivision application"
    if country == "nr":
        from adapters.nauru_land_consent import NauruLandConsent, selector

        for reference in references.values():
            selector(reference.strip())
        return NauruLandConsent(), PublicReadError, "Published land-transfer consent"
    if country == "ga":
        from adapters.gabon_mining_permit import GabonMiningPermit

        return GabonMiningPermit(), PublicReadError, "Gabon Gazette mining permit decision"
    if country == "hr":
        from adapters.croatia_gazette import CroatiaComplaint

        return CroatiaComplaint(), PublicReadError, "Published constitutional complaint decision"
    if country == "tr":
        from adapters.turkiye_rekabet import TurkiyeMergerDecision

        return TurkiyeMergerDecision(), PublicReadError, "Competition Board merger decision"
    if country == "in":
        from adapters.india_cci import IndiaCombinationApproval

        return IndiaCombinationApproval(), PublicReadError, "CCI combination decision"
    if country == "ke":
        from adapters.kenya_pparb import KenyaProcurementReview

        return KenyaProcurementReview(), PublicReadError, "Procurement Administrative Review Board decision"
    if country == "bw":
        from adapters.botswana_cca import BotswanaDecision

        return BotswanaDecision(setting("GOVAPI_BW_CCA_DIR")), PublicReadError, "Saved CCA merger decision"
    if country == "bb":
        from adapters.barbados_planning import BarbadosPlanning

        return BarbadosPlanning(), PublicReadError, "Formal planning application"
    if country == "id":
        from adapters.indonesia_laporgub import CentralJavaComplaint

        return CentralJavaComplaint(), PublicReadError, "Central Java LaporGub complaint"
    if country == "na":
        from adapters.namibia_merger import NamibiaMerger

        return NamibiaMerger(), PublicReadError, "NaCC merger case"
    if country == "hn":
        from adapters.honduras_cdpc import HondurasMerger

        return HondurasMerger(), PublicReadError, "CDPC merger notification"
    if country == "ug":
        from adapters.uganda_ppda import UgandaProcurementAppeal

        return UgandaProcurementAppeal(), PublicReadError, "PPDA Appeals Tribunal decision"
    if country == "lk":
        from adapters.sri_lanka_rti import SriLankaRtiOrder, SubmissionStatusError

        return SriLankaRtiOrder(), SubmissionStatusError, "RTI Commission appeal order"
    if country == "mv":
        from adapters.maldives_tax_appeals import MaldivesTaxAppeal, SubmissionStatusError

        return MaldivesTaxAppeal(), SubmissionStatusError, "Tax Appeal Tribunal public register"
    if country == "jm":
        from adapters.jamaica_gojep import JamaicaContractAward, SubmissionStatusError

        return JamaicaContractAward(), SubmissionStatusError, "GoJEP published contract award"
    if country == "ie":
        from adapters.ireland_planning import IrelandPlanningCaseReader, SubmissionStatusError

        return IrelandPlanningCaseReader(), SubmissionStatusError, "An Coimisiún Pleanála public case"
    return NotifyStatus(country, setting(f"GOVAPI_{country.upper()}_STATUS_KEY")), NotifyStatusError, "delivery"


class ProviderStatuses:
    def __init__(self, path, plugins):
        self.providers = {}
        self.mdex = None
        self.madrid = None
        for country in ("au", "ba", "bn", "ch", "dk", "ee", "il", "lu", "lv", "nz"):
            if plugins.get(country, {}).get("status_adapter") == COUNTRY_ADAPTERS[country]:
                references = {EXAMPLE_ALIAS: EXAMPLE}
                self.providers[country] = (*bind_provider(country, references), references)
        if path is None:
            return
        path = path.resolve()
        if path.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("The status configuration must be outside the Core checkout.")
        try:
            entries = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            raise ValueError("Could not read the local status configuration.") from None
        if not isinstance(entries, dict):
            raise ValueError("Expected a country-to-references status configuration.")
        for country, references in entries.items():
            adapter = COUNTRY_ADAPTERS.get(country)
            if adapter is None or plugins.get(country, {}).get("status_adapter") != adapter:
                raise ValueError("Load the corresponding supported status manifest before configuring a country.")
            max_length = {"cm": 300, "ss": 410, "ki": 660, "lb": 700, "ad": 155, "dm": 535, "et": 360, "ls": 256, "bf": 400, "gd": 400, "ga": 250, "mz": 206, "by": 521, "sn": 340, "tl": 256, "tn": 180, "sc": 650, "mh": 360, "sz": 800, "az": 260, "lc": 300, "kw": 240, "gm": 231, "kh": 140, "ir": 390, "uz": 365, "li": 320, "kg": 650, "bs": 275, "vc": 260, "lr": 560, "xk": 850, "to": 259, "pg": 254, "sb": 320, "la": 1102, "ae": 1102, "pe": 146, "ma": 1600, "bt": 600, "mo": 1750, "bd": 1300, "gh": 5000, "rw": 194, "ne": 194, "cn": 2000, "bo": 512, "bw": 1600, "mk": 512, "mx": 512, "gy": 220, "hn": 2048, "ug": 2048}.get(country, 120)
            if country == "sl":
                max_length = 560
            if country in WIPO_CASES:
                max_length = 450
            if (not isinstance(references, dict) or not references or
                    any(not LOCAL_REFERENCE.fullmatch(alias) or not isinstance(value, str)
                        or not 1 <= len(value.strip()) <= max_length or alias == value.strip().lower()
                        for alias, value in references.items())):
                raise ValueError("Configure each provider reference under a separate local alias.")
            try:
                client, errors, kind = bind_provider(country, references, path.parent)
            except ValueError as error:
                if str(error).startswith(("Set GOVAPI_", "Set UPVS_ENV", "Install cryptography in the Core environment", "Use prh:", "Use fhrs:")):
                    raise
                raise ValueError(f"Invalid local provider credentials for {country}.") from None
            self.providers[country] = (client, errors, kind, references)

    def attach_mdex(self, pilot, plugins):
        if plugins.get(pilot.country, {}).get("status_adapter") != COUNTRY_ADAPTERS[pilot.country]:
            raise ValueError("Load the destination country profile before enabling the MDEX TEST pilot.")
        upstream = self.providers.get(pilot.country)
        if upstream and MDEX_ALIAS in upstream[3]:
            raise ValueError("Reserve my-mdex-test for the synthetic MDEX voyage.")
        self.mdex = pilot

    def list(self, country):
        sources = {}
        if provider := self.providers.get(country):
            sources[provider[2]] = list(provider[3])
        if self.mdex and country == self.mdex.country:
            sources[MDEX_KIND] = [MDEX_ALIAS]
        if self.madrid and (aliases := self.madrid.aliases(country)):
            sources["WIPO Madrid designation"] = aliases
        if not sources:
            raise KeyError("No configured provider for this country.")
        return {"kind": next(iter(sources)) if len(sources) == 1 else "Configured records",
                "references": [alias for group in sources.values() for alias in group]}

    def status(self, country, alias, watch=False):
        if self.madrid and alias in self.madrid.aliases(country):
            try:
                return self.madrid.status(country, alias, watch)
            except PublicReadError:
                raise ProviderStatusError("No verified published Madrid office actions in the selected export.") from None
        if self.mdex and country == self.mdex.country and alias == MDEX_ALIAS:
            try:
                return self.mdex.status(watch=watch)
            except (OSError, sqlite3.Error, PublicReadError):
                raise ProviderStatusError("A correlated MDEX TEST receipt is unavailable in the local journal.") from None
        client, error, kind, references = self.providers[country]
        if alias not in references:
            raise KeyError("Unknown local status alias.")
        reference = references[alias].strip()
        if watch and country == "lu":
            from adapters.luxembourg_petitions import binding as lu_binding

            try:
                record_binding = lu_binding(reference)
            except ValueError:
                raise KeyError("Select a fixed live petition number for Bell.") from None
        if watch and country == "ba":
            from adapters.bosnia_award import binding as ba_binding

            try:
                record_binding = ba_binding(reference)
            except ValueError:
                raise KeyError("Select a fixed e-Nabavke record ID for Bell.") from None
        if watch and country == "us" and not reference.startswith("chicago:live:"):
            raise ProviderStatusError("Bell requires a live Chicago 311 record.")
        if watch and country == "ls" and not reference.startswith("receipt|"):
            raise ProviderStatusError("Bell requires a signed receipt acknowledgement for this alias.")
        if watch and country == "pl" and not reference.startswith("buyer:"):
            raise ProviderStatusError("Select the authorized KSeF TEST buyer invoice for Bell.")
        if watch and country == "bd" and not reference.startswith("bppa:"):
            raise ProviderStatusError("Select a public supplier award to record an observation.")
        if country == "gb" and reference.startswith("fhrs:") and watch:
            raise ProviderStatusError("FSA hygiene ratings are public snapshots and cannot be archived as applicant notifications.")
        if watch and country == "fi" and not reference.startswith("helsinki:"):
            raise ProviderStatusError("Select a public Helsinki record for this observation.")
        if watch and ((country not in PUBLIC_LABELS and country not in ("za", "ss", "bj", "cd", "cg", "cy", "it", "ua", "my", "jp", "no", "rs", "rw", "tn", "ne", "kr", "bo", "hu", "ro", "pe", "bg", "gr", "pl", "pt", "ws", "vu")) or not fixed_alias(alias) or reference == EXAMPLE):
            raise KeyError("A public observation requires a fixed local alias.")
        if country == "cd" and (reference != CD_PILOT or alias != CD_ALIAS):
            raise KeyError("Use the private e-DEF TEST sale alias.")
        if country == "bj" and (reference != BJ_PILOT or alias != BJ_ALIAS):
            raise KeyError("Choose the configured e-MECeF TEST sale.")
        if country == "cy" and (reference != CY_PILOT or alias != CY_ALIAS):
            raise KeyError("Select the controlled CY Notify TEST email.")
        if watch and country == "gr" and (reference != GR_PILOT or alias != GR_ALIAS):
            raise KeyError("Select the original myDATA development ERP invoice.")
        if watch and country == "bg" and (reference != BG_PILOT or alias != BG_ALIAS):
            raise KeyError("Choose the SSeV TEST pilot to watch one message.")
        if watch and country == "pt" and (reference != PT_PILOT or alias != PT_ALIAS):
            raise KeyError("Choose the FE-AP preproduction upload to watch its invoice.")
        if watch and country == "ro" and (reference != RO_PILOT or alias != RO_ALIAS):
            raise KeyError("Choose the original synthetic ANAF upload for Bell.")
        if watch and country == "no" and (alias != NO_ALIAS or reference != NO_PILOT):
            raise KeyError("Select the correspondence sent through the TT02 pilot.")
        if watch and country == "cg" and (alias != CG_ALIAS or reference != CG_PILOT):
            raise KeyError("Select the invoice submitted through the SFEC sandbox pilot.")
        if watch and country == "it" and (alias != IO_ALIAS or reference != IO_PILOT):
            raise KeyError("Select the message sent through the local App IO sandbox pilot.")
        if watch and country == "my" and not (alias == MY_ALIAS and reference == MY_PILOT):
            raise KeyError("Select the invoice submitted through the local MyInvois pilot.")
        if watch and country == "ch" and not reference.startswith("zuerich:"):
            raise KeyError("Choose a fixed Zürich infrastructure report for Bell.")
        try:
            if watch and country == "pe" and not client.receipt_selector(reference):
                raise ValueError("Select a SUNAT BETA summary with its ticket.")
            if watch and country == "za" and not reference.startswith("ocds-9t57fa-"):
                raise ProviderStatusError("Use Bell --za-monthly for eTenders files.")
            if country == "ba":
                result = client.status(reference, watch=watch)
            else:
                result = client.status(reference, alias) if country == "mw" else client.status(reference)
        except ValueError:
            raise ProviderStatusError("The local provider reference could not be used.") from None
        except error as provider_error:
            if country in ("sg", "za"):
                raise ProviderStatusError(str(provider_error)) from None
            if country == "gb" and reference.startswith("fhrs:"):
                raise ProviderStatusError(str(provider_error)) from None
            if country == "fi" and reference.startswith("prh:"):
                raise ProviderStatusError(str(provider_error)) from None
            raise ProviderStatusError("The provider status could not be read with this local configuration.") from None
        if country == "za":
            if watch:
                return {"country": "za", "environment": "prod", "ocid": result["ocid"], "awards": result["awards"]}
            return {"kind": kind, "events": [], **result}
        if country == "sg" and watch:
            from adapters.singapore_gebiz import binding
            from public_case_watch import GEBIZ_STATE, gebiz_snapshot

            if not result["results"]:
                raise ProviderStatusError("No matching GeBIZ rows to archive.")
            rows = [[row["tender_detail_status"], row["award_date"], row["agency"], row["awarded_amt"],
                     row["supplier_name"], row["tender_description"]]
                    for row in result["results"]]
            if "filter" in result:
                for values, row in zip(rows, result["results"]):
                    values.extend((row["tender_no"], row["row_id"]))
            return {"country": "sg", "environment": "prod", "binding": binding(reference),
                    "code": status_code(GEBIZ_STATE), "gebiz": gebiz_snapshot(rows)}
        if country == "sl":
            if watch:
                from adapters.sierra_leone_contracts import binding

                signed = result["contract_signed_on"]
                return {"country": "sl", "environment": "prod", "binding": binding(reference, signed),
                        "code": status_code(result["state"]), "contract_signed_on": signed}
            return {"kind": kind, **result}
        if country in WIPO_CASES:
            if watch:
                code = next(code for code, label in WIPO_LABELS.items() if label == result["state"])
                observation = {"country": country, "environment": "prod", "binding": client.binding(reference), "code": code}
                if "decision_date" in result:
                    observation["decision_date"] = result["decision_date"]
                return observation
            return {"kind": kind, **result}
        if country == "us":
            if not reference.startswith("chicago:"):
                return {"kind": "sandbox case", **result}
            if watch:
                from adapters.chicago_311 import live_binding

                return {"country": "us", "environment": "prod", "binding": live_binding(reference),
                        "code": status_code(result["state"])}
            return result
        if country == "by" and reference.startswith("spt-import|"):
            if watch:
                from adapters.belarus_spt_import import binding as receipt_binding

                return {"country": "by", "binding": receipt_binding(reference),
                        **{key: result[key] for key in ("state", "environment", "environment_source", "receipt_time_local")}}
            return {"kind": "SPT import declaration acknowledgement", **result}
        if country == "dj":
            if watch:
                from adapters.djibouti_cnmp import binding
                from public_case_watch import CNMP_STATE, cnmp_snapshot

                return {"country": "dj", "environment": "prod", "binding": binding(reference),
                        "code": status_code(CNMP_STATE),
                        "cnmp": cnmp_snapshot(reference, result["page"], result["state"], result["lots"])}
            return {"kind": kind, **result}
        if country == "lu" and reference.startswith("live:"):
            if watch:
                from public_case_watch import LU_FIELDS

                return {"country": "lu", "environment": "prod", "binding": record_binding,
                        "code": status_code(result["state"]), **{key: result[key] for key in LU_FIELDS}}
            return {"kind": "Chamber of Deputies · live petition", **result}
        if country == "ba":
            if watch:
                return {"country": "ba", "environment": "prod", "binding": record_binding,
                        "code": status_code(result["state"]), "procurement": result["procurement"]}
            return {"kind": kind, **{key: value for key, value in result.items() if key != "procurement"}}
        if country == "pl" and reference.startswith("buyer:"):
            if watch:
                return {"country": country, **result}
            return {key: value for key, value in result.items() if key != "binding"}
        if country == "pl" and "kind" in result:
            return result
        if country in ("bj", "cd"):
            if watch:
                try:
                    binding = client.archive_binding()
                except ValueError:
                    raise ProviderStatusError("The DGI TEST sale has no matched confirmation receipt.") from None
                return {"country": country, "binding": binding, **result}
            return result
        if country == "cy":
            public = {"kind": kind, **{key: result[key] for key in ("state", "source", "environment", "events")}}
            if watch:
                if "binding" not in result:
                    raise ProviderStatusError("No matched CY Notify TEST gateway receipt.")
                return {"country": country, **public, "binding": result["binding"]}
            return public
        if country == "gr" and reference == GR_PILOT:
            if watch:
                try:
                    binding = client.reference_binding(reference)
                except ValueError:
                    raise ProviderStatusError("The ERP invoice has no confirmed development MARK.") from None
                return {"country": country, "binding": binding, **result}
            return result
        if country == "ph" and reference.startswith("eis:"):
            if watch:
                from adapters.philippines_eis import binding

                return {"country": country, "binding": binding(reference), **result}
            return result
        if country == "bg" and reference == BG_PILOT:
            if watch:
                try:
                    binding = client.reference_binding(reference)
                except ValueError:
                    raise ProviderStatusError("The SSeV message has no confirmed TEST ID.") from None
                return {"country": "bg", "binding": binding, **result}
            return result
        if country in ("ws", "vu"):
            if watch:
                return {"country": country, "kind": kind, "binding": client.binding(reference), **result}
            return {"kind": kind, **result}
        if country == "pt" and reference == PT_PILOT:
            if watch:
                try:
                    binding = client.binding(reference)
                except ValueError:
                    raise ProviderStatusError("No confirmed FE-AP request ID in the journal.") from None
                return {"country": country, "binding": binding, **result}
            return result
        if country == "ro" and reference == RO_PILOT:
            if watch:
                try:
                    binding = client.reference_binding(reference)
                except ValueError:
                    raise ProviderStatusError("The ANAF TEST upload is unconfirmed.") from None
                return {"country": "ro", "binding": binding, **result}
            return result
        if country in ("rw", "pe", "ne", "tn"):
            if watch:
                return {"country": country, "kind": kind, "binding": client.binding(reference), **result}
            return {"kind": kind, **result}
        if country == "bo":
            if watch:
                return {"country": "bo", "kind": kind, "binding": client.binding(reference), **result}
            return {"kind": kind, **result}
        if country == "hu":
            if watch:
                if not result.get("source"):
                    raise ProviderStatusError("Select one original, authenticated NAV TEST reporting item for Bell.")
                return {"country": "hu", "kind": kind, "binding": client.reference_binding(reference), **result}
            return {"kind": kind, **result}
        if country == "kr":
            if watch:
                from adapters.korea_kipris import document_binding

                return {"country": "kr", "kind": kind, "binding": document_binding(reference), **result}
            return {"kind": kind, **result}
        if country == "rs":
            if watch:
                if "change_date" not in result:
                    raise ProviderStatusError("Select a date for the SEF invoice change search.")
                return {"country": "rs", "kind": kind, "environment": "test", "binding": client.reference_binding(reference),
                        "events": result["events"], "change_date": result["change_date"]}
            events = [{"type": event["type"], "timestamp": event["timestamp"]} for event in result["events"]]
            return {"kind": kind, **result, "environment": "test", "events": events}
        if country == "jp":
            if watch:
                from adapters.japan_egov import notice_binding

                if "selected_notice_listed" not in result:
                    raise ProviderStatusError("Choose a fixed e-Gov notice for Bell.")
                return {"country": "jp", "kind": kind, "environment": "test", "binding": notice_binding(reference),
                        "selected_notice_listed": result["selected_notice_listed"]}
            return {"kind": kind, **result}
        if watch and country in ("cg", "no", "it", "my"):
            if "binding" not in result:
                raise ProviderStatusError("The pilot has no matched sandbox response yet.")
            return {key: result[key] for key in ("kind", "environment", "events", "binding")}
        if country == "ls":
            if watch:
                from adapters.lesotho_lekuka_receipt import binding

                return {"country": "ls", "environment": result["environment"], "environment_source": result["environment_source"],
                        "binding": binding(reference), "code": status_code(result["state"])}
            if "file_processing_status" in result:
                kind = "Lekuka offline file processing"
            elif reference.startswith("hash-example|"):
                kind = "Lekuka receipt hash example"
            return {"kind": kind, **result}
        if country == "ir":
            if "invoice_status" in result:
                kind = "Taxpayer v2 invoice lifecycle"
            if watch:
                from adapters.iran_invoice_live import invoice_binding

                try:
                    client.observe(reference, result["state"])
                except error as exc:
                    raise ProviderStatusError(str(exc)) from None
                return {"country": "ir", "environment": result["environment"],
                        "environment_source": result["environment_source"], "binding": invoice_binding(reference),
                        "code": status_code(result["state"])}
            return {"kind": kind, **result}
        if watch:
            if country == "ph" and "retrieved_on" in result:
                raise ProviderStatusError("Choose a live Philippine record for Bell. This result comes from a saved register.")
            bound_reference = reference if country in ("ki", "ae", "bt", "gm", "kw", "la", "mk", "mo", "pg", "sb", "to") else reference.lower()
            if country == "ch":
                bound_reference = reference.split("|", 1)[0]
            elif country == "mv":
                register, _, appeal = reference.rpartition(":")
                register = register or "completed"
                if MALDIVES_APPEALS.get(register) != result["state"]:
                    raise ProviderStatusError("The observed appeal must belong to the configured Tribunal register.")
                bound_reference = f"{register}:{appeal}"
            elif country in ("bw", "lk", "ke", "in", "hr"):
                bound_reference = f"{reference}|{result['decision_date']}"
            elif country == "tr":
                bound_reference = f"{reference}|{result['decision_date']}|{result['subject_digest']}"
            elif country == "hn":
                bound_reference = f"{reference}|{result['document_digest']}"
            elif country == "ug":
                from adapters.uganda_ppda import document_reference

                number, path = document_reference(reference)
                bound_reference = f"{number}|{path}|{result['decision_date']}"
            binding = hashlib.sha256(f"{country}|{bound_reference}".encode()).hexdigest()
            if country == "sc":
                from adapters.seychelles_fsa import binding as surrender_binding

                try:
                    selected_licence = surrender_binding(reference)
                except ValueError as error:
                    raise ProviderStatusError(str(error)) from None
                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": selected_licence, "surrender_effective_on": result["surrender_effective_on"],
                        "notice_published_on": result["notice_published_on"]}
            if country == "az":
                from adapters.azerbaijan_payments import binding as az_binding

                try:
                    licence_binding = az_binding(reference)
                except ValueError as error:
                    raise ProviderStatusError(str(error)) from None
                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": licence_binding, **{k: result[k] for k in ("licence_issue_date", "licence_revocation_date") if k in result}}
            if country == "mh":
                from adapters.marshall_entity_report import binding as report_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": report_binding(reference), "existence_date": result["existence_date"], "report_as_of": result["report_as_of"]}
            if country == "by":
                from adapters.belarus_taxpayer import binding as taxpayer_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": taxpayer_binding(reference), "registration_date": result["registration_date"]}
            if country == "bf":
                from adapters.burkina_sfe import binding as sfe_binding

                return {"country": country, "environment": "prod", "binding": sfe_binding(reference),
                        "code": status_code(result["state"]), "approval_date": result["approval_date"]}
            if country == "gd":
                from adapters.grenada_broker_notice import binding as broker_binding

                return {"country": country, "environment": "prod", "binding": broker_binding(reference),
                        "code": status_code(result["state"]), **{key: result[key] for key in
                        ("notice_dated_on", "registration_expired_on", "cancellation_effective_on") if key in result}}
            if country == "cm":
                from adapters.cameroon_procurement import binding

                return {"country": country, "environment": "prod", "binding": binding(reference),
                        "code": status_code(result["state"]), "observation": result["observation"]}
            if country == "ss":
                from adapters.south_sudan_contract import binding as contract_binding

                return {"country": country, "environment": "prod", "binding": contract_binding(reference),
                        "code": status_code(result["state"]), "observation": result["observation"]}
            if country == "bn":
                from adapters.brunei_judgments import binding as judgment_binding

                return {"country": country, "environment": "prod", "binding": judgment_binding(reference),
                        "code": status_code(result["state"]), "decision_date": result["decision_date"],
                        "pdf_sha256": result["pdf_sha256"]}
            if country == "sm":
                from adapters.san_marino_land import binding as resolution_binding

                return {"country": country, "environment": "prod", "binding": resolution_binding(reference),
                        "code": status_code(result["state"]), "publication_date": result["publication_date"],
                        "pdf_sha256": result["pdf_sha256"]}
            if country == "jm":
                from adapters.jamaica_gojep import binding as award_binding

                return {"country": country, "environment": "prod", "binding": award_binding(reference),
                        "code": status_code(result["state"]), "decision_date": result["decision_date"]}
            if country == "hk":
                from adapters.hong_kong_planning import binding as planning_binding

                return {"country": country, "environment": "prod", "binding": planning_binding(reference),
                        "code": status_code(result["state"]), "decision_date": result["decision_date"],
                        **({"history": result["history"]} if "history" in result else {})}
            if country == "be":
                from adapters.brussels_permits import binding as permit_binding

                return {"country": country, "environment": "prod", "binding": permit_binding(reference),
                        "code": status_code(result["state"]), "notification_date": result.get("notification_date")}
            if country == "mz":
                from adapters.mozambique_intic import binding as cloud_binding

                return {"country": country, "environment": "prod", "binding": cloud_binding(reference),
                        "code": status_code(result["state"]), "register_edition": result["register_edition"],
                        "licence_rows": result["licence_rows"]}
            if country == "gw":
                from adapters.guinea_bissau_procurement import binding as procurement_binding

                return {"country": country, "environment": "prod", "binding": procurement_binding(reference),
                        "code": status_code(result["state"]), "procurement": result["procurement"]}
            if country == "ni":
                from adapters.nicaragua_gaceta import binding as publication_binding

                return {"country": country, "environment": "prod", "binding": publication_binding(reference),
                        "code": status_code(result["state"]), "publication": result["publication"]}
            if country == "lb":
                from adapters.lebanon_procurement import binding as lot_binding

                return {"country": country, "environment": "prod", "binding": lot_binding(reference),
                        "code": status_code(result["state"]), "published_history": result["published_history"]}
            if country == "ad":
                from adapters.andorra_ombudsman import binding as complaint_binding

                return {"country": country, "environment": "prod", "binding": complaint_binding(reference),
                        "code": status_code(result["state"]), "published_history": result["published_history"]}
            if country == "sn":
                from adapters.senegal_procurement_appeal import binding as appeal_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": appeal_binding(reference), "filing_received_on": result["filing_received_on"],
                        "decision_date": result["decision_date"]}
            if country == "tl":
                from adapters.timor_bank_licence import binding as bank_grant_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": bank_grant_binding(reference), "notice_published_on": result["notice_published_on"]}
            if country == "sz":
                from adapters.eswatini_intention import binding as notice_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": notice_binding(reference), "notice_published_on": result["notice_published_on"]}
            if country == "uz":
                from adapters.uzbekistan_napp import binding as licence_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": licence_binding(reference), "order_date": result["order_date"],
                        "licence_issue_date": result["licence_issue_date"]}
            if country == "lc":
                from adapters.saint_lucia_fsra import binding as insurer_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": insurer_binding(reference), "business_class": result["business_class"]}
            if country == "lr":
                from adapters.liberia_award import binding as liberia_binding

                if "observation" in result:
                    return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                            "binding": liberia_binding(reference), "observation": result["observation"]}
                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": liberia_binding(reference), "award_at": result["award_at"],
                        "package_published_at": result["package_published_at"]}
            if country == "li":
                from adapters.liechtenstein_fma import binding as trust_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": trust_binding(reference), "licence_change_date": result["licence_change_date"],
                        "report_as_of": result["report_as_of"]}
            if country == "kg":
                from adapters.kyrgyz_procurement import binding as award_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": award_binding(reference), "award_date": result["award_date"],
                        "compiled_release_date": result["compiled_release_date"]}
            if country == "bs":
                from adapters.bahamas_central_bank import binding as institution_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": institution_binding(reference), "register_as_of": result["register_as_of"]}
            if country == "xk":
                from adapters.kosovo_procurement import binding as award_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": award_binding(reference), "award_date": result["award_date"]}
            if country == "et":
                from adapters.ethiopia_receipt_order import binding as order_binding

                binding = order_binding(reference)
            if country == "sb":
                binding = client.binding(reference)
            if country == "vc":
                from adapters.vincent_insurers import insurance_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": insurance_binding(reference), "licence_period_start": result["licence_period_start"],
                        "licence_period_end": result["licence_period_end"]}
            if country == "la":
                return {"country": country, "environment": "prod", "code": status_code(result["state"]), "binding": binding,
                        "authorization_date": result["authorization_date"], "expiry_date": result["expiry_date"]}
            if country == "cn":
                from adapters.china_samr import clearance_binding

                binding = clearance_binding(reference)
            elif country == "ma":
                from adapters.morocco_onssa import permit_binding

                binding = permit_binding(reference, result["state"])
            elif country == "gh":
                from adapters.ghana_award import award_binding

                binding = award_binding(reference)
            elif country == "mn":
                from adapters.mongolia_petition import petition_binding

                binding = petition_binding(reference)
            elif country == "bd":
                from adapters.bangladesh_award import award_binding

                return {"country": country, "environment": "prod", "code": status_code(result["state"]),
                        "binding": award_binding(reference), "notification_date": result["notification_date"],
                        "contract_signing_date": result["contract_signing_date"]}
            elif country == "bh":
                binding = result["offer_binding"]
            if country == "ua":
                return {"country": country, "environment": "prod", "kind": kind,
                        "binding": binding, "events": result["events"]}
            state = result["state"]
            if state not in PUBLIC_LABELS[country]:
                raise ProviderStatusError("The public register returned an unfamiliar status.")
            return {"country": country, "environment": "prod", "code": status_code(state), "binding": binding}
        output = {"kind": kind, "state": result["state"], "events": result["events"]}
        if country == "gb" and not reference.startswith("fhrs:"):
            output["kind"] = "delivery"
        if country == "sg":
            output.update((key, result[key]) for key in (
                "tender_no", "filter", "tender_count", "record_count", "results", "source", "source_url", "licence_url",
                "dataset_updated_at", "dataset_freshness", "read_at", "attribution", "retrieval", "environment",
            ) if key in result)
        if country == "et":
            output.update((key, result[key]) for key in ("source", "source_url", "environment", "retrieval"))
        if country == "dm":
            output.update((key, result[key]) for key in ("source", "source_url", "retrieval", "decision_date", "decision_date_printed") if key in result)
        if country == "ki":
            output.update((key, result[key]) for key in ("award_year", "approved_value_aud", "source", "source_url", "retrieval"))
        if country == "nr":
            output.update((key, result[key]) for key in ("source", "source_url", "retrieval", "decision_date", "publication_date"))
        if country == "ga":
            output.update((key, result[key]) for key in ("source", "decision_date", "publication_date", "application_dated_on") if key in result)
        if country == "mz":
            output.update((key, result[key]) for key in ("licence_category", "licence_rows", "register_edition", "source", "source_url", "retrieval"))
        if country == "sa":
            output.update(environment=result["environment"], source=result["source"])
        if country in ("cg", "no", "it", "my") and "kind" in result:
            output.update(kind=result["kind"], environment=result["environment"])
        if country == "fi" and "kind" in result:
            output["kind"] = result["kind"]
            if "updated_datetime" in result:
                output.update(updated_datetime=result["updated_datetime"], source=result["source"],
                              source_url=result["source_url"], environment="prod")
            if "trade_register_status_code" in result:
                output.update((key, result[key]) for key in (
                    "trade_register_status_code", "business_id_status_code", "company_situations",
                    "registration_date", "end_date", "record_last_modified", "read_at", "source",
                    "source_url", "licence_url", "attribution", "environment",
                ))
        if country == "gb" and reference.startswith("fhrs:"):
            output.update((key, result[key]) for key in (
                "scheme", "rating_value", "rating_date", "new_rating_pending", "read_at",
                "source", "source_url", "licence_url", "attribution", "environment",
            ))
            output["kind"] = result["kind"]
        if country == "mk":
            output.update(contract_date=result["contract_date"], bureau_dispatch_date=result["bureau_dispatch_date"],
                          source=result["source"])
        if country == "ph":
            output["kind"] = result["kind"]
            if "retrieved_on" in result:
                output.update(source=result["source"], retrieved_on=result["retrieved_on"])
        if country == "bd" and reference.startswith("bppa:"):
            output.update(notification_date=result["notification_date"], contract_signing_date=result["contract_signing_date"],
                          source=result["source"], retrieval=result["retrieval"])
        if country == "bd" and "kind" in result:
            output["kind"] = result["kind"]
        if country in ("pg", "sb"):
            output.update(source=result["source"], registration_date=result["registration_date"])
        if country == "to":
            output.update(source=result["source"], ct_commencement_date=result["ct_commencement_date"],
                          classification_register_as_of=result["classification_register_as_of"])
        if country == "sc":
            output.update((key, result[key]) for key in ("source", "retrieval", "surrender_effective_on", "notice_published_on"))
        if country == "az":
            output.update({k: result[k] for k in ("source", "retrieval", "licence_issue_date", "licence_revocation_date") if k in result})
        if country == "mh":
            output.update(source=result["source"], existence_date=result["existence_date"], report_as_of=result["report_as_of"])
        if country == "bf":
            output.update((key, result[key]) for key in ("approval_date", "source", "source_url", "retrieval"))
        if country == "gd":
            output.update((key, result[key]) for key in ("registration_expired_on", "cancellation_effective_on", "notice_dated_on", "source", "source_url", "retrieval")
                          if key in result)
        if country == "cm":
            output.update((key, result[key]) for key in ("tender_number", "buyer", "invitation_id", "decisions",
                                                         "source", "source_url", "retrieval", "environment"))
        if country == "ss":
            output.update((key, result[key]) for key in ("source", "source_url", "retrieval", "environment"))
            if "registration" in result:
                output.update(kind="PPDAA provider registration", registration=result["registration"])
            else:
                output.update(record_id=result["record_id"], bid_number=result["bid_number"])
                if "bid" in result:
                    output.update(kind="PPDAA tender notice", bid=result["bid"], pdf_url=result["pdf_url"])
                else:
                    output["contract"] = result["contract"]
        if country == "gw":
            output.update((key, result[key]) for key in ("award", "contract", "contract_source_url", "source",
                                                         "source_url", "retrieval", "environment"))
        if country == "ni":
            from public_case_watch import NI_DETAILS

            output.update((key, result[key]) for key in ("issue", "publication_date", "errata", "source",
                                                         "source_url", "retrieval", "environment", *NI_DETAILS))
        if country == "lb":
            output.update((key, result[key]) for key in ("published_history", "source", "source_url", "retrieval", "environment"))
        if country == "ad":
            output.update((key, result[key]) for key in ("report_year", "published_history", "source", "source_url", "retrieval"))
        if country == "sn":
            output.update((key, result[key]) for key in ("source", "filing_received_on", "decision_date", "retrieval"))
        if country in ("sz", "tl"):
            output.update(source=result["source"], notice_published_on=result["notice_published_on"], retrieval=result["retrieval"])
        if country == "uz":
            output.update(source=result["source"], order_date=result["order_date"],
                          licence_issue_date=result["licence_issue_date"], retrieval=result["retrieval"])
        if country == "lr" and "decision" in result:
            output.update(kind="Liberia PPCC award decision", source=result["source"], source_url=result["source_url"],
                          retrieval=result["retrieval"], decision=result["decision"])
        elif country == "lr" and "buyer_search" in result:
            output.update(kind="Liberia PPCC buyer tenders", source=result["source"], source_url=result["source_url"],
                          retrieval=result["retrieval"], buyer_search=result["buyer_search"])
        elif country == "lr" and "buyer_awards" in result:
            output.update(kind="Liberia PPCC buyer awards", source=result["source"], source_url=result["source_url"],
                          retrieval=result["retrieval"], buyer_awards=result["buyer_awards"])
        elif country == "lr" and "supplier_history" in result:
            output.update(kind="Liberia PPCC supplier awards", source=result["source"], source_url=result["source_url"],
                          retrieval=result["retrieval"], supplier_history=result["supplier_history"])
        elif country == "lr" and "tender" in result:
            output.update(kind="Liberia PPCC tender", source=result["source"], source_url=result["source_url"],
                          retrieval=result["retrieval"], tender=result["tender"])
        elif country == "lr":
            output.update(source=result["source"], award_at=result["award_at"],
                          package_published_at=result["package_published_at"], retrieval="operator-saved")
        if country == "lc":
            output.update(source=result["source"], source_url=result["source_url"], retrieval=result["retrieval"],
                          class_of_business=result["class_of_business"], register_as_of=result["register_as_of"])
        if country == "by":
            output["registration_date"] = result["registration_date"]
        if country in ("by", "gm", "kh", "kw"):
            output.update(source=result["source"], source_url=result["source_url"], retrieval=result["retrieval"])
        if country == "li":
            output.update(source=result["source"], retrieval=result["retrieval"],
                          licence_change_date=result["licence_change_date"], report_as_of=result["report_as_of"])
        if country == "kg":
            output.update(source=result["source"], retrieval=result["retrieval"], award_date=result["award_date"],
                          compiled_release_date=result["compiled_release_date"])
        if country == "bs":
            output.update(source=result["source"], register_as_of=result["register_as_of"], retrieval=result["retrieval"])
        if country == "xk":
            output.update(source=result["source"], award_date=result["award_date"], retrieval="operator-saved")
        if country == "sb":
            output["retrieval"] = "operator-saved"
        if country == "vc":
            output.update(source=result["source"], licence_period_start=result["licence_period_start"],
                          licence_period_end=result["licence_period_end"])
        if country == "la":
            output.update(source=result["source"], authorization_date=result["authorization_date"], expiry_date=result["expiry_date"])
        if country == "ae":
            output.update(source=result["source"], certificate_issued_date=result["certificate_issued_date"],
                          certificate_expiry_date=result["certificate_expiry_date"])
        if country == "ma":
            output.update(source=result["source"], approval_issued_date=result["approval_issued_date"], register_as_of=result["register_as_of"])
        if country == "ng":
            output.update(approval_date=result["approval_date"], source=result["source"])
        if country == "cn":
            output["review_completed_date"] = result["review_completed_date"]
        if country in ("cn", "gy", "hr", "sm"):
            output["publication_date"] = result["publication_date"]
        if country in ("sm", "bn"):
            output.update(pdf_pages=result["pdf_pages"], pdf_sha256=result["pdf_sha256"])
        if country == "th":
            output["award_date"] = result["award_date"]
        if country == "tw" and "latest_response_date" in result:
            output["latest_response_date"] = result["latest_response_date"]
        if country == "vn" and "processing_date" in result:
            output["processing_date"] = result["processing_date"]
        if country == "tt":
            output["status_date"] = result["status_date"]
        if country == "na":
            output.update(received_date=result["received_date"], source=result["source"])
        if country == "bb":
            output.update(received_at=result["received_at"], source=result["source"])
        if country in ("bh", "bt", "bw", "ch", "cn", "gh", "mo", "gy", "hk", "hn", "hr", "id", "in", "mn", "th", "tr", "tt", "tw", "vn"):
            output["source"] = result["source"]
        if country == "ch":
            output["kind"] = result.get("kind", "Federal Assembly petition")
            output["retrieved_on"] = result["retrieved_on"]
        if country in ("bt", "mo", "gh", "bw", "na", "ie", "hk", "ch", "jm", "bn", "ph", "mc", "lk", "ke", "ug", "in", "tr", "hr") and "decision_date" in result:
            output["decision_date"] = result["decision_date"]
        if country == "hk" and "history" in result:
            output["history"] = result["history"]
        if country == "be" and "notification_date" in result:
            output["notification_date"] = result["notification_date"]
        if country in ("si", "sk", "se"):
            output["environment"] = "test"
        return output
