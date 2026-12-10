# Limitations and trust model

Lethe is an inspection and evidence tool. It is not a legal compliance certification.

- A scan can only report what its enabled scanners detect in the inspected content.
- Sampled video inspection is not exhaustive.
- A no-detections result does not prove that a dataset contains no personal information.
- YuNet is preferred when its checksum-verified model is installed; otherwise Lethe falls back
  to the offline Haar detector. Both can miss small, profile, occluded, masked or motion-blurred
  faces. Published model benchmarks are not a guarantee of recall on a specific robot dataset.
- Audio is detected as a stream only; speech content is not analysed.
- The initial Parquet scanner checks schema labels and selected string patterns in bounded batches. It does not infer identity from numeric trajectories or understand arbitrary numeric arrays. Motion/control columns are review signals, not proof of personal data.
- Depth maps, point clouds, meshes, 3D poses and geometry are not yet semantically inspected.
- Container metadata inspection records tag key names, not tag values.
- File paths in scan reports and passports are represented by salted identifiers. These are
  pseudonyms, not anonymization; common paths may be guessed because verification requires the
  salt to be public.
- The scan hashes the inventory before and after media inspection. This detects ordinary
  concurrent changes, but it is not an immutable snapshot and cannot detect a file changed and
  then restored byte-for-byte between checks.
- A file hash proves integrity relative to a recorded digest; it does not prove who created it.
- An Ed25519 signature proves that the corresponding private key signed a payload; it does not
  establish the signer's real-world identity or authority.
- A signed consent statement proves that the statement was signed, not that consent was genuinely
  obtained, informed, valid, or legally sufficient.
- A hash of a consent document binds the referenced bytes; it does not prove authenticity or
  legal effect.
- Consent, collection provenance, dataset licensing, and permission for a specific training use
  are distinct claims.

Lethe must preserve unknown and unavailable states. It must never convert missing evidence into
a positive verification result.
- Enhancement variants (low-light, sharpen, upscale, rotation) raise recall on some hard frames
  but guarantee nothing. Very small faces, heavy occlusion, masks, extreme angles and faces seen
  only as reflections in mirrors, glass or screens may still be missed.
- Frame-quality checks are simple heuristics. Bright white screens or documents can be flagged
  as glare, and dark but valid scenes as low light. A quality-limited video's negative results
  are explicitly unreliable; the reverse (good quality) does not make a negative result proof.
- OCR reads a bounded subset of sampled frames, and can miss small, stylised, low-resolution or
  partly hidden text. Pattern matches (phone, ID-like, plate-like) are heuristics: they produce
  false positives and false negatives, and there is no dedicated licence-plate detector.
- The HTML page verifies a signature only. It cannot check that dataset files are unchanged
  and it depends on the browser's WebCrypto support for Ed25519.
