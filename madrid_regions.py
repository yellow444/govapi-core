"""Three regional Madrid offices and their catalogue jurisdiction links."""

REGIONAL_GUIDE = "https://github.com/yellow444/govapi-core/blob/main/docs/countries/MADRID_REGIONAL_OFFICES.md"

REGIONS = {
    "oa": {
        "office": "oa",
        "name": "OAPI",
        "authority": "African Intellectual Property Organization",
        "members": "BEN BFA CMR CAF TCD COM COG CIV GAB GIN GNQ MLI MRT NER GNB SEN TGO".split(),
        "protocol_in_force": "2015-03-05",
        "source": "https://oapi.int/en/system-operation/",
        "protocol_source": "https://www.wipo.int/documents/d/madrid-system/information-notices-en-2014-madrid_2014_22.pdf",
    },
    "bx": {
        "office": "bx",
        "name": "Benelux",
        "authority": "Benelux Office for Intellectual Property",
        "members": ["BEL", "LUX", "NLD"],
        "protocol_in_force": "1998-04-01",
        "source": "https://www.wipo.int/edocs/mdocs/madrid/en/mm_ld_wg_13/mm_ld_wg_13_3.pdf#page=2",
        "protocol_source": "https://www.wipo.int/documents/d/madrid-system/information-notices-en-1998-madrid_1998_02.pdf",
    },
    "em": {
        "office": "em",
        "name": "European Union",
        "authority": "European Union Intellectual Property Office",
        "members": "AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE".split(),
        "protocol_in_force": "2004-10-01",
        "source": "https://www.euipo.europa.eu/en/help-centre/tm/faq-international-registration",
        "protocol_source": "https://www.wipo.int/documents/d/madrid-system/information-notices-en-2004-madrid_2004_14.pdf",
        "membership_source": "https://european-union.europa.eu/principles-countries-history/eu-countries_en",
    },
}


def regional_directory():
    return {"regional_services": [
        {"id": "madrid-" + office, "service": "WIPO Madrid designation", "guide": REGIONAL_GUIDE, **region}
        for office, region in REGIONS.items()
    ]}


def office_profile(office):
    region = REGIONS[office]
    return {
        "id": office, "country": f"{region['name']} ({office.upper()})", "scope": "regional-office",
        "platform": "WIPO Madrid designation", "summary": f"Published actions for a designation at {region['authority']}.",
        "fields": {}, "bell": False, "status_enabled": True,
        "steps": [
            {"title": "Select the registration alias", "detail": "Read the recorded actions for this regional designation.",
             "source": "Madrid regional office guide", "url": REGIONAL_GUIDE},
            {"title": "Check the office evidence", "detail": "Use the office's decision to determine the exact territorial and goods or services scope.",
             "source": region["authority"], "url": region["source"]},
        ],
    }
