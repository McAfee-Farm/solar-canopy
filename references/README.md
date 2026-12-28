# References

Documents the design relies on, saved on 27 December 2026 so the numbers can be traced without a network connection.
Manufacturer documents are revised from time to time; check for a newer edition before ordering.

| File | What it is | Used for | Source |
|---|---|---|---|
| `datasheets/Aptos_DNA-120-BF10-460W_datasheet_Ref121924.pdf` | PV module datasheet | Electrical ratings, dimensions, weight, mechanical load, clamp zone | https://www.aptossolar.com/wp-content/uploads/2025/01/DNA-120-BF10-460W_Datasheet_Ref.121924.pdf |
| `datasheets/EG4_FlexBOSS18_spec_sheet_v1.0.9.pdf` | Inverter specification sheet | MPPT count, current and voltage limits | https://eg4electronics.com/wp-content/uploads/2024/12/EG4-FlexBOSS18-Hybrid-Inverter-Spec-Sheet.pdf |
| `datasheets/EG4_FlexBOSS18_user_manual_v1.1.3.pdf` | Inverter manual | String rules, terminals, rapid-shutdown transmitter | https://eg4electronics.com/wp-content/uploads/2024/12/EG4-FlexBOSS18-Hybrid-Inverter-User-Manual.pdf |
| `electrical/IMO_SI32_DC_isolator_manual.pdf` | DC isolator manual | Ratings by wiring configuration, terminals | https://signaturesolar.com/content/IMO/1576001-manual.pdf |
| `electrical/Staubli_MC4_barrel_crimp_spec.pdf` | MC4 connector specification | Wire range, ratings | https://signaturesolar.com/content/documents/Staubli/SOL-Barrel-Crimp-11014098-en.pdf |
| `code_reports/ICC-ES_ESR-3050_Simpson_post_bases_MPBZ_CBSQ.pdf` | Evaluation report, Simpson MPBZ moment post base | Allowable loads, stiffness, pedestal and reinforcement (Table 11, Fig. 11A) | https://icc-es.org/wp-content/uploads/report-directory/ESR-3050.pdf |
| `code_reports/ICC-ES_ESR-4239_PermaColumn_SturdiWall_brackets.pdf` | Evaluation report, Perma-Column Sturdi-Wall and Sturdi-Wall Plus post brackets (issued April 2020; check for a current edition) | Alternative post base looked at after review round 4 and not adopted: shear and uplift values, Table 2; no moment value in the report | https://www.midwestpermacolumn.com/wp-content/uploads/2022/08/ESR-4239-Sturdi-Wall-Products.pdf |
| `datasheets/PermaColumn_SturdiWall_design_and_use_guide_2020.pdf` | Maker's design guide for the same brackets (17 MB) | SWP88: bending 49,430 lb-in about one axis only, dry service, stiffness 4,400 in-k/rad (Table 15.1 and its footnotes) | https://www.midwestpermacolumn.com/wp-content/uploads/2022/07/SW-Design-and-Use-Guide-2020-8.pdf |
| `code_reports/ICC-ES_ESR-2613_Simpson_hurricane_ties_H10A.pdf` | Evaluation report, Simpson hurricane ties | H10A allowable loads | https://icc-es.org/wp-content/uploads/report-directory/ESR-2613.pdf |
| `code_reports/ICC-ES_ESR-1622_Simpson_ABU_post_bases.pdf` | Evaluation report, Simpson ABU standoff bases | Why a standoff base was not used (uplift rating) | https://icc-es.org/wp-content/uploads/report-directory/ESR-1622.pdf |
| `code_reports/ICC-ES_ESR-2236_Simpson_SDS_screws.pdf` | Evaluation report, Simpson SDS screws | Screws supplied with the post base (Table 2); the SDS 1/4 x 4-1/2 in screws that fasten the bent rafters to the posts (Table 3 values, Table 4A spacing, shank diameter in section 3.2) | https://icc-es.org/wp-content/uploads/report-directory/ESR-2236.pdf |
| `code_reports/ICC-ES_ESR-2105_Simpson_straps.pdf` | Evaluation report, Simpson strap ties | MSTA36 strap across each beam butt joint: steel and nail values (Table 3) | https://icc-es.org/wp-content/uploads/report-directory/ESR-2105.pdf |
| `racking/IronRidge_XR100_rail_cut_sheet.pdf` | Rail cut sheet | Section properties, weight | https://files.ironridge.com/pitched-roof-mounting/resources/cutsheets/IronRidge_Cut_Sheet_XR100_Rail_US.pdf |
| `racking/IronRidge_XR100_flush_mount_certification_OH_ASCE7-16.pdf` | Engineer's span letter for Ohio | Background only: it covers roofs, not open canopies | https://files.ironridge.com/pitched-roof-mounting/resources/certification/XR100/IronRidge_XR100Flush_Certification_UFO_OH-716.pdf |
| `racking/IronRidge_GF1_L-foot_certification_letter.pdf` | L-foot attachment letter | Allowable uplift and lateral load per attachment | https://files.ironridge.com/pitched-roof-mounting/resources/certification/IronRidge_QM_GF1_Certification.pdf |
| `racking/IronRidge_Flush_Mount_installation_manual.pdf` | Racking installation manual | Torques, clamp use, bonding | https://files.ironridge.com/pitched-roof-mounting/resources/brochures/IronRidge_Flush_Mount_Installation_Manual.pdf |
| `lumber/SouthernPine_design_values_tables_1-2.pdf` | Southern Pine reference design values, dimension lumber | Checked against `design/materials.toml` | https://www.southernpine.com/wp-content/uploads/2024/01/TABLES_1-2_USE.pdf |
| `lumber/SouthernPine_design_values_tables_3-4.pdf` | Southern Pine reference design values, timbers | 8x8 post values | https://www.southernpine.com/wp-content/uploads/2024/01/TABLES_3-4_USE.pdf |
| `permitting/AES_Ohio_Level1_interconnection_application.pdf` | Utility application form | Interconnection, if AES Ohio is the serving utility | https://www.aes-ohio.com/sites/default/files/2023-02/AES-Ohio-Level-1-Interconnection-Reference-Application-Feb2023.pdf |
| `permitting/AES_Ohio_distribution_interconnection_standard_2026-02.pdf` | Utility technical standard | Disconnect and inspection requirements | https://www.aes-ohio.com/sites/aesvault.com/files/2026-02/AES-Ohio-Distribution-Interconnection-Standard-02-11-2026.pdf |
| `weather/nsrdb_tmy_greene_county_oh.csv` | Hourly typical-year weather (NSRDB PSM V3, TMY 2020) for the site's grid cell (cell number and coordinates removed from the file) | Production model input | NREL PVWatts v8 API, https://developer.nlr.gov/docs/solar/pvwatts/v8/ |
| `weather/pvwatts_v8_crosscheck_tilt25.json` | PVWatts v8 result for the same array (coordinates and station details removed) | Cross-check of annual production | Same API |

Not saved here because they are copyrighted standards: ASCE 7-16, NDS 2018 and its Supplement, NEC 2023 (NFPA 70), the 2024 Ohio Building
Code, ACI 318-19. The calculation documents cite the sections used.

Not found in a citable form: a datasheet for the 8 AWG PV wire (product page:
https://signaturesolar.com/500-ft-8-awg-copper-pv-wire-black-and-red-30-amp/). Read the ratings off the wire jacket.
