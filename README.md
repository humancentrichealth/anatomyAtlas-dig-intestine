# anatomyAtlas-dig-intestine

Modular first-party human anatomy and Sanctuary pathology-cue element (`dig-intestine`) in the [`humancentrichealth`](https://github.com/orgs/humancentrichealth/) biological atlas.

**3D Geometry Tier:** `512³` Octree (`~120,000` triangles, `tencent/Hunyuan3D-2.1` → Holographic `.10d` v2 `HOLO` `0x0306` + `MAT4`/`MEMF` `Q42EMF64` v4, **`0` RGBA textures**)

![RTX 5070 Vulkan 3D Preview — anatomyAtlas-dig-intestine](previews/hero-v2/three-quarter-view-assumed.png)

## Multi-Modal Sealed Asset Package (`0` RGBA — Pure `Q42EMF64` v4 Spectral & Biophysical Fields)

| Modality | Path | Specification |
| :--- | :--- | :--- |
| **Unified Multi-Modal Bundle** | `dist/dig-intestine-hero-v2.hmc` | Sealed `QBDL` v1 `.hmc` packaging geometry, `Q42EMF64` v4, `Matter-64`, `.q42` semantics, and `.vibe` provenance |
| **Holographic 10D v2 Geometry** | `dist/dig-intestine-hero-v2-emf.10d` | `HOLO` (`0x0306`) + `MAT4`/`MEMF` bound to `FIELD_KIND_ELECTROMAGNETIC` (`0x0100`), `0` `SurfaceReading` RGBA8, Castagnoli CRC-32C |
| **Biophysical Electromagnetic Field** | `dist/dig-intestine-v4.emf` | `Q42EMF64` v4 Gabriel-Gabriel 4-Cole-Cole dielectric/conductivity + physiological dipole + spectral chromophores |
| **Continuum Matter Volume** | `dist/dig-intestine.m64` | `Matter-64` multi-scale strata volume (`L0`–`L6`) |
| **Physiological Audio (`QAC` v1)** | `dist/dig-intestine.qac` | `Canonical 4-mode QAC v1 auscultation cue (PCM + STFT + HOA + modal)` |
| **Ontology & Vibe Provenance** | `ontology/element.q42` | 48-byte `NQuin` vault embedding element semantics + SHA-256 attested `.vibe` source |
| **Pathology-to-Dyad Cue Rules** | `ontology/pathology-cues.q42` | Sanctuary biomarker/pathology → `PhysiologicalEmfOverride8` visual indicator bindings (`conditions/pathology-hooks.n3`) |
| **Editable VibeScript Sources** | `source/` | Editable `.vibe` / `.n3` / `.shex` / `.shacl.ttl` authoring sources |

## Sanctuary Pathology-to-Dyad Visual Indicator & Co-Inquiry Output

Natural persons holding private Sanctuary health records (`sanctuary://selfhood/personal-anatomy-dyad/...`) can project pathology, laboratory, or imaging observations onto this element via non-destructive `PhysiologicalEmfOverride8` (`Q42EMF64` v4 chromophore, hydration, thermal, and dipole modulation) without altering canonical geometry:

- **Monitored Biomarker / Ontology Codes:** `LOINC:1975-2,LOINC:1742-6,LOINC:6768-6` • `DOID:4450,HP:0001392`
- **Recommended Cutaway & Intrinsic Radial Depth:** `coronal-hepatobiliary-and-enteric-lumen` (`d in [0.10..0.65]`)
- **Epistemic Badge Tiers:** `Tier A` (Directly Measured Personal Evidence) • `Tier B` (Cohort-Calibrated Estimate) • `Tier C` (Literature Inquiry Overlay)
- **What It Measures (Plain-Language Cue):** Reflects hepatocyte metabolism, biliary bilirubin clearance, or gastrointestinal mucosal integrity.
- **Clinician Co-Inquiry Prompt:** *"Does this liver/digestive marker pattern relate more to hepatocellular processing or ductal clearance?"*
- **Clinical Governance Gate:** `held-pending-qualified-review` (non-diagnostic personal sense-making and clinician co-inquiry; never an autonomous medical diagnosis).

## Licensing, Moral Rights & Human-Rights Stewardship

Custodianship stays with natural persons and community stewards under human rights, human dignity, human agency, moral and material interests of the author (UDHR Article 27(2) / ICESCR Article 15(1)(c)), sanctuary / selfhood, and the Permissive Commons.

- **Copyright:** Copyright (c) 2026 Timothy Charles Holborn (`https://www.linkedin.com/in/ubiquitous/` | `timothy.holborn@gmail.com`)
- **License:** Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International ([`CC BY-NC-ND 4.0`](LICENSE) / [`LICENSE-QUALIA`](LICENSE-QUALIA))
