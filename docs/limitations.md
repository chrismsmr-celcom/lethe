# Limitations and trust model

Lethe v0.1 is an inspection and evidence tool. It is not a legal compliance certification.

- A scan can only report what its enabled scanners detect in the inspected content.
- Sampled video inspection is not exhaustive inspection.
- A clean scan does not prove that a dataset contains no personal information.
- A file hash proves integrity relative to a recorded digest; it does not prove who created the file.
- An Ed25519 signature proves that the corresponding private key signed a payload; it does not by itself establish the signer's real-world identity.
- A signed consent statement proves that the statement was signed, not that consent was genuinely obtained, informed, valid, or legally sufficient.
- A hash of a consent document binds the referenced bytes; it does not prove the document's authenticity or legal effect.
- Consent, collection provenance, dataset licensing, and permission for a specific training use are distinct claims.

Lethe must preserve unknown and unavailable states. It must never convert missing evidence into a positive verification result.
