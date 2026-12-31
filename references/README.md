# References

Documents the design relies on, saved on 27 December 2026 so the numbers can be traced without a network connection.
Manufacturer documents are revised from time to time; check for a newer edition before ordering.

| File | What it is | Used for | Source |
|---|---|---|---|
| `datasheets/New_Holland_T2410_dimensions_p1.png` | New Holland Boomer 4000 and T2400 specifications, p. 1 | R4 tire dimensions for access study, saved 2026-12-29 | https://www.manualsdir.com/screens/202901/1.png |
| `datasheets/Caterpillar_420F_AEHQ6846_00.pdf` | Caterpillar 420F and 420F IT specifications | Transport dimensions and bucket options, pp. 13–15, saved 2026-12-29 | https://d3is8fue1tbsks.cloudfront.net/PDF/Caterpillar/420F.pdf |
| `datasheets/Aptos_DNA-120-BF10-460W_datasheet_Ref121924.pdf` | PV module datasheet | Electrical ratings, dimensions, weight, mechanical load, mounting holes | https://www.aptossolar.com/wp-content/uploads/2025/01/DNA-120-BF10-460W_Datasheet_Ref.121924.pdf |
| `datasheets/Aptos_M10_single_glass_installation_060925.pdf` | Aptos installation manual | Round 8, saved 2026-12-29. Clamping and overcurrent guidance, pp. 1–4, 9–10. Confirm applicability to delivered revision. | https://www.aptossolar.com/wp-content/uploads/2025/06/108120132144_Single-Glass_Installation-Manual_060925.pdf |
| `datasheets/Aptos_DNA-120-BF10-460W_datasheet_Ref01052026.pdf` | Revised module datasheet | Round 8, saved 2026-12-29. Identification only pending nameplate check. | https://www.aptossolar.com/wp-content/uploads/2026/01/DNA-120-BF10-460W_Datasheet_WRef.01052026.pdf |
| `datasheets/EG4_FlexBOSS18_spec_sheet_v1.0.9.pdf` | Inverter specification sheet | MPPT count, current and voltage limits | https://eg4electronics.com/wp-content/uploads/2024/12/EG4-FlexBOSS18-Hybrid-Inverter-Spec-Sheet.pdf |
| `datasheets/EG4_FlexBOSS18_user_manual_v1.1.3.pdf` | Inverter manual | String rules, terminals, rapid-shutdown transmitter | https://eg4electronics.com/wp-content/uploads/2024/12/EG4-FlexBOSS18-Hybrid-Inverter-User-Manual.pdf |
| `electrical/IMO_SI32_DC_isolator_manual.pdf` | DC isolator manual | Ratings by wiring configuration, terminals | https://signaturesolar.com/content/IMO/1576001-manual.pdf |
| `electrical/Staubli_MC4_barrel_crimp_spec.pdf` | MC4 connector specification | Wire range, ratings | https://signaturesolar.com/content/documents/Staubli/SOL-Barrel-Crimp-11014098-en.pdf |
| `code_reports/ICC-ES_ESR-3050_Simpson_post_bases_MPBZ_CBSQ.pdf` | Evaluation report, Simpson MPBZ moment post base | Allowable loads, stiffness, pedestal and reinforcement (Table 11, Fig. 11A) | https://icc-es.org/wp-content/uploads/report-directory/ESR-3050.pdf |
| `code_reports/ICC-ES_ESR-4239_PermaColumn_SturdiWall_brackets.pdf` | Evaluation report, Perma-Column Sturdi-Wall and Sturdi-Wall Plus post brackets (issued April 2020; **superseded** by the 2025 edition listed under "Post base alternatives") | Alternative post base looked at after review round 4 and not adopted: shear and uplift values, Table 2; no moment value in the report | https://www.midwestpermacolumn.com/wp-content/uploads/2022/08/ESR-4239-Sturdi-Wall-Products.pdf |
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

## Post base alternatives (round 11)

Saved on 29 December 2026 while looking for a base that could carry an open frame (comparison study, section 7).

| File | What it is | Used for | Source |
|---|---|---|---|
| `code_reports/ICC-ES_ESR-4239_PermaColumn_SturdiWall_brackets_rev2026-02.pdf` | Evaluation report, Perma-Column Sturdi-Wall and Sturdi-Wall Plus (reissued April 2025, revised February 2026; supersedes the 2020 copy) | Post base alternatives, saved 2026-12-29: SWP88 moment 4,120 lb-ft about one axis and stiffness 6,500 lb-ft/deg, dry service (Table 2, p. 5); SW88 not designed for moment (section 4.1.1, Table 1) | https://icc-es.org/wp-content/uploads/report-directory/ESR-4239.pdf |
| `code_reports/ICC-ES_ESR-4238_PermaColumn_precast_columns.pdf` | Evaluation report, Perma-Column precast concrete columns | Post base alternatives, saved 2026-12-29: note only, bracket values in Table 3, p. 7 | https://icc-es.org/wp-content/uploads/report-directory/ESR-4238.pdf |
| `code_reports/ICC-ES_ESR-2787_MiTek_cast-in-place_column_bases.pdf` | Evaluation report, MiTek cast-in-place connectors and column bases | Post base alternatives, saved 2026-12-29: connection must be considered pinned (section 4.1.4, p. 5); sizes to 6x6 | https://icc-es.org/wp-content/uploads/report-directory/ESR-2787.pdf |
| `code_reports/ICC-ES_ESR-3449_MiTek_caps_and_bases.pdf` | Evaluation report, MiTek caps and bases (Florida filing copy) | Post base alternatives, saved 2026-12-29: PAU88 has no moment or lateral capacity (Table 7, p. 13) | https://www.floridabuilding.org/upload/PR_Tech_Docs/FL17239_R11_AE_ESR-3449%20rev%20Aug%2026.pdf |
| `code_reports/TER-1648_OZCO_8x8_post_base.pdf` | Technical evaluation report, OZCO 8x8 post base (2012 IBC) | Post base alternatives, saved 2026-12-29: uplift, lateral and download (Table 1, p. 2) | https://ozcobp.com/wp-content/uploads/2021/10/TER-1648_OZCObp-8X8-PB-LS.pdf |
| `datasheets/Rothoblaas_X10_post_base_USA_NDS_2025-04.pdf` | Rothoblaas X10 post base, US design values | Post base alternatives, saved 2026-12-29: two-axis moment and tested stiffness (pp. 4-5) | https://www.rothoblaas.com/attachments/298710-product-321/04-x10-technical-data-sheet-us-usa-nds.pdf |
| `datasheets/Rothoblaas_F70_post_base_USA_NDS_2025-11.pdf` | Rothoblaas F70 post base, US design values | Post base alternatives, saved 2026-12-29: one-axis moment and stiffness (p. 6) | https://www.rothoblaas.com/attachments/281903-product-793/11_F70_USA.pdf |
| `datasheets/MiTek_USP_column_bases_catalog_2020_p88-91.pdf` | MiTek USP catalog pages, column bases (2020) | Post base alternatives, saved 2026-12-29: KCB88 and KCBQ88 uplift; not designed for moment (pp. 88-89) | https://www.mitek-us.com/wp-content/uploads/files/pdf/catalog/2020/04-Caps%20and%20Bases/Caps%20and%20Bases_Column%20Bases.pdf |
| `datasheets/Simpson_CB_column_base_C-C-2019.pdf` | Simpson CB column base catalog pages (2019, distributor-hosted copy) | Post base alternatives, saved 2026-12-29: CB88 uplift (pp. 78-79) | https://supplyhog.nyc3.cdn.digitaloceanspaces.com/orgill/docs/Simpson_Strong_Tie_100318716_Specification_Sheet.pdf |

## Sourcing guide documents

Saved on 29 December 2026 while looking up the parts in the sourcing guide.

| File | What it is | Used for | Source |
|---|---|---|---|
| `code_reports/IAPMO-UES_ER-192_Simpson_SDWS_screws.pdf` | Evaluation report, Simpson SDWS screws | Sourcing guide: structural wood screw values | https://forms.iapmo.org/ues_reports/reports/er_0192.pdf |
| `code_reports/ICC-ES_ESR-1078_FastenMaster_screws.pdf` | Evaluation report, FastenMaster structural screws | Sourcing guide: alternative structural screw | https://d3g5z6m6vcoqo2.cloudfront.net/resources/ESR-1078_2024-01-24-144426_anoa.pdf |
| `datasheets/Simpson_CCQ_CCOQ_column_caps_C-C-2021_p88-89.pdf` | Simpson CCQ/CCOQ column cap catalog pages (2021, distributor-hosted copy), saved 2026-12-31 | S6: stock cap for welding to steel posts, uplift and download, note 9 | https://www.fastenersplus.com/cdn/shop/files/CCQ_ECCQ_Load_Table.pdf |
| `datasheets/Simpson_MPBZ_moment_post_base_C-C-2021_p80-81.pdf` | Simpson MPBZ moment post base catalog pages (2021, distributor-hosted copy), saved 2026-12-31 | Footnote 9: the maker's three-term sum for combined loads (S5-4, M-3); footnote 10: stiffness x 0.75 for 3 % post shrinkage | https://www.fastenersplus.com/cdn/shop/files/MPB-Moment-Post-Bases.pdf |
| `datasheets/Simpson_nails_product_data_flier.pdf` | Maker's flier, Simpson Strong-Drive SCN connector nails | Sourcing guide: connector nail part numbers | https://www.buildsite.com/pdf/simpsonstrongtie/Simpson-Strong-Tie-Nails-Product-Data-2249078.pdf |
| `datasheets/Simpson_fasteners_specification_sheet_Orgill_103682315.pdf` | Simpson fastener specification sheet (distributor-hosted copy) | Sourcing guide: structural screw part numbers | https://supplyhog.nyc3.cdn.digitaloceanspaces.com/orgill/docs/Simpson_Strong_Tie_103682315_Specification_Sheet.pdf |
| `datasheets/Sika_Sikaflex-1A_data_sheet.pdf` | Sealant data sheet | Sourcing guide: sealant for the L-foot lag holes | https://usa.sika.com/dam/dms/us01/q/sikaflex_-1a.pdf |
| `datasheets/Sika_Sikaflex_Construction_Sealant_data_sheet.pdf` | Sealant data sheet | Sourcing guide: alternative sealant | https://usa.sika.com/dam/dms/us01/l/pds-cpd-Sikaflex%20Construction%20Sealant-us.pdf |
| `racking/IronRidge_parts_catalog.pdf` | Maker's parts catalogue | Sourcing guide: racking part numbers | https://files.ironridge.com/IronRidge_Parts_Catalog.pdf |
| `racking/IronRidge_EFO_universal_end_tech_brief.pdf` | End clamp tech brief | Sourcing guide: end clamp selection | https://files.ironridge.com/pitched-roof-mounting/resources/brochures/IronRidge_EFO_Universal_End_Tech_Brief.pdf |
| `racking/IronRidge_QM_GF1_installation_manual.pdf` | L-foot installation manual | Sourcing guide: lag screw and L-foot installation | https://files.ironridge.com/pitched-roof-mounting/resources/brochures/IronRidge_QM_GF1_Installation_Manual.pdf |
| `racking/IronRidge_UFO_family_tech_brief.pdf` | Clamp family tech brief | Sourcing guide: clamp selection | https://files.ironridge.com/pitched-roof-mounting/resources/brochures/UFO_Family_Tech_Brief.pdf |
| `racking/IronRidge_bonding_hardware_cut_sheet.pdf` | Bonding hardware cut sheet | Sourcing guide: bonding part numbers | https://files.ironridge.com/pitched-roof-mounting/resources/cutsheets/IronRidge_Cut_Sheet_Bonding_Hardware.pdf |
| `racking/IronRidge_end_fastening_object_cut_sheet.pdf` | End clamp cut sheet | Sourcing guide: end clamp part number | https://files.ironridge.com/pitched-roof-mounting/resources/cutsheets/IronRidge_Cut_Sheet_End_Fastening_Object.pdf |
| `racking/IronRidge_grounding_lug_cut_sheet.pdf` | Grounding lug cut sheet | Sourcing guide: grounding lug part number | https://files.ironridge.com/pitched-roof-mounting/resources/cutsheets/IronRidge_Cut_Sheet_Grounding_Lug.pdf |
| `racking/IronRidge_L-foot_cut_sheet.pdf` | L-foot cut sheet | Sourcing guide: L-foot part number | https://files.ironridge.com/pitched-roof-mounting/resources/cutsheets/IronRidge_Cut_Sheet_L-Foot.pdf |
| `racking/IronRidge_UFO_cut_sheet.pdf` | Universal clamp cut sheet | Sourcing guide: mid clamp part number | https://files.ironridge.com/pitched-roof-mounting/resources/cutsheets/IronRidge_Cut_Sheet_UFO.pdf |
| `racking/IronRidge_XR100_BOSS_splice_cut_sheet.pdf` | Rail splice cut sheet | Sourcing guide: splice part number | https://files.ironridge.com/pitched-roof-mounting/resources/cutsheets/IronRidge_Cut_Sheet_XR100_BOSS_Bonded_Structural_Splice.pdf |
| `electrical/nVent_ERICO_CP58_specification_sheet.pdf` | Ground rod clamp specification sheet | Sourcing guide: ground rod clamp | https://assets.unilogcorp.com/267/ITEM/DOC/nVent_ERICO_CP58_Specification_Sheet.pdf |
| `electrical/nVent_ERICO_100032674_specification_sheet.pdf` | Ground clamp specification sheet (distributor-hosted copy) | Sourcing guide: rebar ground clamp (EK16, EK17) | https://cx1.unilogcorp.com/cx1/view/catalogs/api/asset/v1/dam/assets/ITEM/DOC/file/187/Erico_100032674_Specification_Sheet.pdf |
| `electrical/EG4_Tigo_compatibility_letter_2025-01-07.pdf` | Inverter and rapid-shutdown compatibility letter | Sourcing guide: rapid-shutdown receiver choice | https://cdn.prod.website-files.com/5fad551d7419c7a0e9e4aba4/67b8eb111c3ba03d34ac39f0_EG4%C2%A0&%C2%A0Tigo%C2%A0Compatibility%C2%A0Letter(Jan7%C2%A02025).pdf |
| `electrical/Tigo_TS4-A-F_datasheet_20250710.pdf` | Rapid-shutdown receiver datasheet | Sourcing guide: receiver ratings | https://cdn.prod.website-files.com/5fad551d7419c7a0e9e4aba4/688276b9f911953631c3be72_002-00222-00%201.1%20Datasheet%20TS4-A-F%20(725W)%2020250710%20-%20EN.pdf |
| `electrical/Tigo_TS4_Flex_MLPE_part_numbers_20260727.pdf` | Rapid-shutdown part-number sheet | Sourcing guide: receiver part number | https://cdn.prod.website-files.com/5fad551d7419c7a0e9e4aba4/6a6ce7585c3697a79e671ebc_002-00249-00%201.2%20Tigo%20TS4%20Flex%20MLPE%20Part%20Numbers%2020260727.pdf |
| `electrical/EG4_Hybrid_Series_RSD_wiring_guide.pdf` | Rapid-shutdown wiring guide | Sourcing guide: rapid-shutdown wiring | https://eg4electronics.com/wp-content/uploads/2025/04/EG4-Hybrid-Series-Rapid-Shutdown-RSD-Wiring-Guide.pdf |
| `electrical/Southwire_cable_49637.pdf` | Southwire cable data sheet | Sourcing guide: 6 AWG THWN-2 grounding conductor | https://cabletechsupport.southwire.com/en/cablespec/download_cable/?cable=49637&country=US |
| `electrical/Southwire_spec_45411.pdf` | Southwire wire specification | Sourcing guide: 8 AWG PV wire | https://cabletechsupport.southwire.com/en/cablespec/download_spec/?spec=45411&country=US |
| `electrical/Cantex_Sch40_special_radius_elbow_bell_end_sell_sheet.pdf` | Elbow sell sheet, bell end | Sourcing guide: conduit fittings | https://www.cantexinc.com/Portals/0/Documents/Product-Literature/Schedule_40_Elbow_Special_Radius_Bell_End_Sell_Sheet.pdf |
| `electrical/Cantex_Sch40_conduit_submittal_sheet.pdf` | Conduit submittal sheet | Sourcing guide: Schedule 40 conduit part numbers and dimensions | https://www.cantexinc.com/Portals/0/Documents/Submittal%20Sheets/ConduitSch40.pdf |
| `electrical/Cantex_Sch40_special_radius_elbow_plain_end_sell_sheet.pdf` | Elbow sell sheet, plain end | Sourcing guide: conduit fittings | https://www.cantexinc.com/Portals/0/Schedule_40_Elbow_Special_Radius_Plain_End_Sell_Sheet.pdf |
| `electrical/IMO_solar_isolator_range_catalogue_farnell_1811753.pdf` | DC isolator range catalogue (distributor-hosted copy) | Sourcing guide: isolator enclosure and cable entries | https://www.farnell.com/datasheets/1811753.pdf |
| `electrical/MidNite_SPD_spec_sheet.pdf` | Surge protector specification sheet | Sourcing guide: surge protector ratings | https://www.solar-electric.com/lib/wind-sun/MN-SPD-specs.pdf |
| `electrical/MidNite_SPD_brochure.pdf` | Surge protector brochure | Sourcing guide: surge protector selection | https://www.solar-electric.com/lib/wind-sun/SPD-brochure.pdf |
| `electrical/MidNite_SPD_installation_manual.pdf` | Surge protector installation manual | Sourcing guide: surge protector wiring | https://www.solar-electric.com/lib/wind-sun/SPD-installation.pdf |
| `electrical/IMO_solar_isolator_catalogue.pdf` | DC isolator range catalogue | Sourcing guide: isolator enclosure and cable entries | https://www.solar-electric.com/lib/wind-sun/imo-solar-range.pdf |
| `datasheets/Sonotube_round_concrete_forms_brochure.pdf` | Form tube brochure | Sourcing guide: pier form tubes | https://www.sonoco.com/sites/default/files/files/Sonotube%C2%AE%20Round%20Concrete%20Forms%20product%20brochure.pdf |
| `datasheets/Sonotube_commercial_CSI_specs.pdf` | Form tube guide specification | Sourcing guide: pier form tubes | https://www.sonoco.com/sites/default/files/files/Sonotube%C2%AE%20Round%20or%20Commercial%20CSI%20Specs.pdf |
| `datasheets/Vestil_BOLPP-72-4.5_bollard_sheet.pdf` | Bollard product sheet | Sourcing guide: steel bollard | https://vestil.com/skur-pdf.php?Model=BOLPP-72-4.5 |
| `datasheets/Dayton_Superior_bar_support_handbook.pdf` | Bar support handbook (distributor-hosted copy) | Sourcing guide: rebar supports under the pier cages | https://www.bestmaterials.com/PDF_Files/DAYTON-SUPERIOR-BAR-SUPPORT-HANDBOOK.pdf |
| `lumber/SouthernPine_300_pressure_treated_2024-01.pdf` | Southern Pine pressure-treated lumber guide | Sourcing guide: treated lumber specification | https://www.southernpine.com/wp-content/uploads/2023/09/300_Pressure-Treated_0124_L.pdf |

Not saved: the Cantex product catalogue (20 MB; read for the Schedule 80 conduit part numbers A53BE12 and A53BC12 and the
elbow numbers; the three Cantex sheets above cover the rest: https://www.cantexinc.com/Portals/0/cantex-product-catalog_1.pdf),
the Hubbell Quazite polymer concrete box catalogue used for the pull box (27.8 MB, over the 25 MB limit set for this
folder: https://assets.usesi.com/product-media/catalogs/118619_catalog.pdf) and the Heyco solar products catalogue used for the
wire clips (the site did not serve it to a script: https://www.heyco.com/wp-content/uploads/2024/08/Sun_Products_Catalog.pdf).

Web pages consulted (not saved). Seller and product pages for single parts are not repeated here.

- https://awpa.com/info/technical/homeowners : treatment use categories for the lumber
- https://www.southernpine.com/resources/specifying-southern-pine-lumber/standard-sizing/ : dressed lumber sizes
- https://seblog.strongtie.com/2016/03/corrosion-resistance-classification/ : corrosion classes of connector and fastener coatings
- https://coppercare.com/preservatives/copper-naphthenates/tenino : field preservative for cut ends
- https://www.portlandbolt.com/technical/faqs/bolt-thread-lengths/ : hex bolt thread lengths
- https://www.portlandbolt.com/technical/nut-compatibility-chart/ : nut grades for the bolts
- https://www.strongtie.com/standoffpostbases_castinplacepostbases/mpb_base/p/mpbz : post base model numbers
- https://www.fastenmaster.com/products/timberlok : alternative structural screw
- https://www.tigoenergy.com/partners/eg4 : rapid-shutdown compatibility
- https://www.sonoco.com/na/products/industrial-paper-packaging/tubes-cores/sonotube-concrete-forms/commercial : form tube sizes
- https://vestil.com/product.php?FID=671 : steel bollard models
