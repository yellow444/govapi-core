# Saint Kitts and Nevis · track a cargo manifest

The Customs and Excise Department's [Cargo Management SOP](https://skncustoms.com/cmsapi/uploads/Asycuda%20Manuals/Cargo%20Management%20SOP.pdf) documents carrier and consolidator work in ASYCUDA World. A stored manifest is not Customs acceptance. The carrier or authorized agent can amend before registration. A consolidator notifies the carrier through ASYCUDA email, after which the carrier validates the degroupage. XML upload and web services are listed as supported input paths.

## Bell checks

For an authorized carrier account, identify the manifest and transport-document references, observe the transition from stored to registered, and confirm whether validation generates an event visible on a later read. Keep notices distinct: the documented ASYCUDA email is an inter-participant workflow notification, not evidence of an applicant-addressed Customs decision. No public external case lookup contract is established.

## Retrieve a registered manifest

The [carrier manual](https://skncustoms.com/cmsapi/uploads/Asycuda%20Manuals/Cargo%20Manifest%20Carrier%20Users%27%20Manual%20New.pdf#page=26) describes **General Segment → FIND** for an existing manifest. The [2014 SOP](https://skncustoms.com/cmsapi/uploads/Asycuda%20Manuals/Cargo%20Management%20SOP.pdf#page=14) identifies registration by number, date and time. Compare those fields after a new read. Registration confirms acceptance of the manifest. Cargo release requires separate evidence.

The [manifest structure guide](https://skncustoms.com/cmsapi/uploads/Asycuda%20Manifest/manifest%20structure.pdf) (version 1.5, December 2013) describes XML exchange. Confirm the current schema with Customs before validating a carrier file. Registration evidence comes from the existing manifest lookup.
